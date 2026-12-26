#!/usr/bin/env python3
"""Cross-platform environment & dependency checker for dark-hologram-beat-video.
Zero third-party pip dependencies required.
"""
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys


def run_ver(cmd, pattern=None):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=10)
        lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
        if pattern:
            for ln in lines:
                if re.search(pattern, ln):
                    return ln
        return lines[0] if lines else ""
    except Exception:
        return ""


def find_blender():
    cand = shutil.which("blender")
    if cand:
        return cand
    patterns = [
        r"D:\**\blender-4.*\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/usr/local/bin/blender",
        "/usr/bin/blender",
    ]
    for pat in patterns:
        if "*" in pat:
            hits = sorted(glob.glob(pat, recursive=("**" in pat)), reverse=True)
            if hits:
                return hits[0]
        elif os.path.isfile(pat):
            return pat
    return None


def find_ffmpeg_pair():
    ff = shutil.which("ffmpeg")
    fp = shutil.which("ffprobe")
    if not ff:
        hits = glob.glob(
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*FFmpeg*\**\ffmpeg.exe"),
            recursive=True,
        )
        if hits:
            ff = hits[0]
            cand_fp = os.path.join(os.path.dirname(ff), "ffprobe.exe")
            if os.path.isfile(cand_fp):
                fp = cand_fp
    return ff, fp


def find_headless_browser():
    for name in ("msedge", "microsoft-edge", "google-chrome", "chrome", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    fixed = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for p in fixed:
        if os.path.isfile(p):
            return p
    return None


def find_fonts():
    font_dirs = [
        r"C:\Windows\Fonts",
        "/Library/Fonts",
        "/System/Library/Fonts",
        os.path.expanduser("~/Library/Fonts"),
        "/usr/share/fonts",
    ]
    all_fonts = []
    for d in font_dirs:
        if os.path.isdir(d):
            for root, _, files in os.walk(d):
                for fn in files:
                    if fn.lower().endswith((".ttf", ".otf", ".ttc")):
                        all_fonts.append(os.path.join(root, fn))

    def pick(keywords):
        for kw in keywords:
            for p in all_fonts:
                if kw.lower() in os.path.basename(p).lower():
                    return p
        return None

    return {
        "sans_bold": pick(["Noto Sans SC Bold", "NotoSansSC-Bold", "SourceHanSans", "msyhbd"]),
        "serif_heavy": pick(["Source Han Serif SC Heavy", "SourceHanSerif", "NotoSerifSC"]),
        "calligraphy": pick(["STXINGKA", "STKaiti", "KaiTi"]),
        "math_serif": pick(["cambriab", "DejaVuSerif-Bold", "Times"]),
    }


def main():
    blender = find_blender()
    blender_ver = run_ver([blender, "--version"], r"^Blender\s+\d+\.") if blender else ""
    ffmpeg, ffprobe = find_ffmpeg_pair()
    ffmpeg_ver = run_ver([ffmpeg, "-version"]) if ffmpeg else ""
    ffmpeg_major = None
    m = re.search(r"ffmpeg version\s+(\d+)\.", ffmpeg_ver)
    if m:
        ffmpeg_major = int(m.group(1))
    browser = find_headless_browser()
    fonts = find_fonts()

    has_libx264 = False
    if ffmpeg:
        try:
            r = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=10)
            has_libx264 = "libx264" in (r.stdout or "")
        except Exception:
            pass

    report = {
        "os": platform.platform(),
        "python": sys.version.split()[0],
        "blender": {"path": blender, "version": blender_ver, "ok": bool(blender)},
        "ffmpeg": {
            "path": ffmpeg,
            "ffprobe": ffprobe,
            "version": ffmpeg_ver,
            "major": ffmpeg_major,
            "filter_script_flag": "-/filter_complex" if (ffmpeg_major is not None and ffmpeg_major >= 9) else "-filter_complex_script",
            "has_libx264": has_libx264,
            "ok": bool(ffmpeg and ffprobe and has_libx264),
        },
        "headless_browser": {"path": browser, "ok": bool(browser)},
        "fonts": fonts,
    }
    report["all_required_ok"] = (
        report["blender"]["ok"] and report["ffmpeg"]["ok"] and report["headless_browser"]["ok"]
    )

    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=== dark-hologram-beat-video Environment Check ===")
        print(f"OS / Python       : {report['os']} | Python {report['python']}")
        print(f"Blender           : {'OK' if report['blender']['ok'] else 'MISSING'} | {blender_ver or '-'} | {blender or '-'}")
        print(f"FFmpeg (libx264)  : {'OK' if report['ffmpeg']['ok'] else 'MISSING'} | major={ffmpeg_major} ({report['ffmpeg']['filter_script_flag']}) | {ffmpeg or '-'}")
        print(f"ffprobe           : {'OK' if ffprobe else 'MISSING'} | {ffprobe or '-'}")
        print(f"Headless Browser  : {'OK' if report['headless_browser']['ok'] else 'MISSING'} | {browser or '-'}")
        print("Recommended Fonts :")
        for k, v in fonts.items():
            print(f"  - {k:12s}: {v or 'NOT FOUND (install or override path)'}")
        print("==================================================")
        print("STATUS:", "READY" if report["all_required_ok"] else "MISSING REQUIRED TOOLS (see references/prerequisites-and-setup.md)")

    sys.exit(0 if report["all_required_ok"] else 1)


if __name__ == "__main__":
    main()
