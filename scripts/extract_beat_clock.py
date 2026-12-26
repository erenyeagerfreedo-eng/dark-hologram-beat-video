#!/usr/bin/env python3
"""Constant beat master-clock extractor using 5ms broadband onset flux
+ optional reference-video audio/video start_time offset checker.

Zero third-party pip dependencies required (uses Python stdlib wave/struct/math).
"""
import argparse
import json
import math
import shutil
import struct
import subprocess
import sys
import wave


def probe_stream_offsets(video_path):
    ffp = shutil.which("ffprobe")
    if not ffp:
        import glob, os
        hits = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*FFmpeg*\**\ffprobe.exe"), recursive=True)
        ffp = hits[0] if hits else None
    if not ffp:
        return None
    cmd = [ffp, "-v", "error", "-show_entries", "stream=codec_type,start_time", "-of", "json", video_path]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
    if r.returncode != 0:
        return None
    data = json.loads(r.stdout or "{}")
    v_start = a_start = None
    for s in data.get("streams", []):
        st = float(s.get("start_time", 0.0) or 0.0)
        if s.get("codec_type") == "video" and v_start is None:
            v_start = st
        elif s.get("codec_type") == "audio" and a_start is None:
            a_start = st
    if v_start is None or a_start is None:
        return None
    return {"video_start_s": v_start, "audio_start_s": a_start, "audio_minus_video_s": round(a_start - v_start, 6)}


def load_wav_mono_flux(wav_path, hop_ms=5.0, start_s=0.0, end_s=None):
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        if sw != 2:
            raise ValueError(f"Expected 16-bit PCM WAV, got {sw * 8}-bit. Convert via: ffmpeg -i in -vn -acodec pcm_s16le -ar 48000 -ac 2 out.wav")
        i0 = max(0, int(round(start_s * sr)))
        i1 = nframes if end_s is None else min(nframes, int(round(end_s * sr)))
        wf.setpos(i0)
        raw = wf.readframes(i1 - i0)

    duration_s = nframes / sr
    hop = max(1, int(round(sr * hop_ms / 1000.0)))
    # Fast broadband + high-pass (first-difference) energy flux per 5ms bin
    samples = struct.unpack(f"<{len(raw) // 2}h", raw)
    n_mono = len(samples) // nch
    prev_e = 0.0
    prev_hp_e = 0.0
    flux = []
    times = []
    prev_x = 0.0
    for idx in range(0, n_mono - hop, hop):
        e = 0.0
        hp_e = 0.0
        base = idx * nch
        for k in range(hop):
            if nch == 1:
                x = samples[base + k] / 32768.0
            else:
                x = 0.5 * (samples[base + k * nch] + samples[base + k * nch + 1]) / 32768.0
            d = x - prev_x
            prev_x = x
            e += x * x
            hp_e += d * d
        e = math.sqrt(e / hop)
        hp_e = math.sqrt(hp_e / hop)
        # Emphasize transient attacks (both kick body + crisp click)
        val = max(0.0, e - prev_e) * 0.45 + max(0.0, hp_e - prev_hp_e) * 1.15
        flux.append(val)
        times.append(start_s + idx / sr)
        prev_e, prev_hp_e = e, hp_e
    return times, flux, duration_s, hop_ms / 1000.0


def pick_onsets(times, flux, min_gap_s=0.14):
    if not flux:
        return []
    mean_v = sum(flux) / len(flux)
    var_v = sum((v - mean_v) ** 2 for v in flux) / len(flux)
    std_v = math.sqrt(var_v)
    thresh = mean_v + 1.45 * std_v
    peaks = []
    for i in range(1, len(flux) - 1):
        v = flux[i]
        if v >= thresh and v >= flux[i - 1] and v >= flux[i + 1]:
            t = times[i]
            if not peaks or (t - peaks[-1][0]) >= min_gap_s:
                peaks.append((t, v))
            elif v > peaks[-1][1]:
                peaks[-1] = (t, v)
    return peaks


def fit_constant_grid(onsets, bpm_min=90.0, bpm_max=150.0, dt_hop=0.005):
    if len(onsets) < 4:
        raise ValueError(f"Too few transient onsets detected ({len(onsets)}). Try lowering --start-s or checking audio.")
    ot = [p[0] for p in onsets]
    ow = [p[1] for p in onsets]
    # Coarse search on period P (step 2ms)
    p_lo = 60.0 / bpm_max
    p_hi = 60.0 / bpm_min

    def score_grid(period, phi):
        s = 0.0
        sigma = 0.022
        inv_2s2 = 1.0 / (2.0 * sigma * sigma)
        for t, w in zip(ot, ow):
            r = (t - phi) % period
            if r > period * 0.5:
                r -= period
            s += w * math.exp(-(r * r) * inv_2s2)
        return s

    best = (0.0, p_lo, 0.0)
    p = p_lo
    while p <= p_hi:
        # Phase histogram peak for candidate period
        bins = max(16, int(round(p / 0.010)))
        hist = [0.0] * bins
        for t, w in zip(ot, ow):
            b = int(((t % p) / p) * bins) % bins
            hist[b] += w
        best_b = max(range(bins), key=lambda k: hist[k])
        phi0 = (best_b + 0.5) * (p / bins)
        sc = score_grid(p, phi0)
        if sc > best[0]:
            best = (sc, p, phi0)
        p += 0.001

    # Fine refinement (step 0.0001s period, 0.001s phase)
    _, bp, bphi = best
    best_fine = best
    for ip in range(-25, 26):
        cp = bp + ip * 0.0001
        if cp < p_lo or cp > p_hi:
            continue
        for iph in range(-20, 21):
            cphi = (bphi + iph * 0.001) % cp
            sc = score_grid(cp, cphi)
            if sc > best_fine[0]:
                best_fine = (sc, cp, cphi)

    _, final_p, final_phi = best_fine
    # Residuals for close beats (|r| < 40ms)
    res_ms = []
    for t in ot:
        r = (t - final_phi) % final_p
        if r > final_p * 0.5:
            r -= final_p
        if abs(r) <= 0.045:
            res_ms.append(abs(r) * 1000.0)
    mean_res = (sum(res_ms) / len(res_ms)) if res_ms else 999.0
    max_res = max(res_ms) if res_ms else 999.0
    return final_p, final_phi, mean_res, max_res, len(res_ms), len(ot)


def main():
    ap = argparse.ArgumentParser(description="Fit constant beat master clock from 16-bit PCM WAV.")
    ap.add_argument("--wav", required=True, help="Path to 16-bit PCM WAV file")
    ap.add_argument("--ref-video", default=None, help="Optional reference MP4 to check audio/video start_time offset")
    ap.add_argument("--start-s", type=float, default=0.0, help="Start analysis window in seconds (skip intros without drums)")
    ap.add_argument("--end-s", type=float, default=None, help="End analysis window in seconds")
    ap.add_argument("--bpm-min", type=float, default=90.0)
    ap.add_argument("--bpm-max", type=float, default=150.0)
    ap.add_argument("--pre-lead", type=float, default=0.020, help="Visual anticipation lead (s) offsetting 24fps + AAC delay")
    ap.add_argument("--out", default=None, help="Optional output JSON path")
    args = ap.parse_args()

    times, flux, duration_s, dt_hop = load_wav_mono_flux(args.wav, hop_ms=5.0, start_s=args.start_s, end_s=args.end_s)
    onsets = pick_onsets(times, flux)
    period, phi, mean_res, max_res, matched, total_onsets = fit_constant_grid(onsets, args.bpm_min, args.bpm_max, dt_hop)
    bpm = 60.0 / period

    beats = []
    m = 0
    while True:
        bt = phi + m * period
        if bt > duration_s:
            break
        beats.append({"m": m, "beat_s": round(bt, 4), "trigger_s": round(max(0.0, bt - args.pre_lead), 4)})
        m += 1

    ref_offset = probe_stream_offsets(args.ref_video) if args.ref_video else None

    result = {
        "wav": args.wav,
        "duration_s": round(duration_s, 4),
        "bpm": round(bpm, 3),
        "beat_p": round(period, 5),
        "beat_phi": round(phi, 4),
        "pre_lead": args.pre_lead,
        "matched_onsets": matched,
        "total_onsets": total_onsets,
        "mean_residual_ms": round(mean_res, 2),
        "max_residual_ms": round(max_res, 2),
        "ref_video_offsets": ref_offset,
        "beats": beats,
    }

    print(f"BPM={result['bpm']} | P={result['beat_p']}s | phi={result['beat_phi']}s | PRE_LEAD={args.pre_lead}s")
    print(f"Matched {matched}/{total_onsets} onsets | residual mean={mean_res:.1f}ms, max={max_res:.1f}ms")
    if ref_offset:
        print(f"Ref video offset: video={ref_offset['video_start_s']}s, audio={ref_offset['audio_start_s']}s -> seek ref video by +{ref_offset['audio_minus_video_s']}s for side-by-side sync!")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()
