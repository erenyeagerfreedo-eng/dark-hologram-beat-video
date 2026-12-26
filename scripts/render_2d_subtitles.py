#!/usr/bin/env python3
"""Batch-export crisp 1920x1080 transparent RGBA 2D vector subtitles via headless
Edge / Chrome (using an isolated temp --user-data-dir to avoid profile pipe locks).

Spec JSON format:
[
  {"name": "sub_top", "text": "TITLE TEXT", "pos": "top: 20px;", "color": "#ffffff", "size": "38px", "letter_spacing": "0.20em"},
  {"name": "sub_bot", "text": "SUBTITLE",   "pos": "bottom: 46px;", "color": "#fff5dc", "size": "42px", "letter_spacing": "0.18em"}
]
"""
import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile


def find_browser():
    for name in ("msedge", "microsoft-edge", "google-chrome", "chrome", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    for p in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ):
        if os.path.isfile(p):
            return p
    return None


def find_ffprobe():
    fp = shutil.which("ffprobe")
    if fp:
        return fp
    import glob
    hits = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*FFmpeg*\**\ffprobe.exe"), recursive=True)
    return hits[0] if hits else None


def main():
    ap = argparse.ArgumentParser(description="Export transparent 1920x1080 subtitle PNGs via headless Edge/Chrome.")
    ap.add_argument("--spec", required=True, help="Path to subtitle spec JSON")
    ap.add_argument("--out-dir", required=True, help="Output directory for HTML + PNG")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    args = ap.parse_args()

    browser = find_browser()
    if not browser:
        print("ERROR: No Edge/Chrome/Chromium binary found.", file=sys.stderr)
        sys.exit(1)
    ffprobe = find_ffprobe()

    with open(args.spec, "r", encoding="utf-8") as f:
        items = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    tmp_profile = tempfile.mkdtemp(prefix="headless_sub_")
    try:
        for it in items:
            name = it["name"]
            text = html.escape(it["text"]).replace("\n", "<br>")
            pos = it.get("pos", "bottom: 46px;")
            color = it.get("color", "#ffffff")
            size = it.get("size", "42px")
            ls = it.get("letter_spacing", "0.18em")
            font = it.get("font_family", '"Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif')
            doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><style>
  html, body {{ width: {args.width}px; height: {args.height}px; margin: 0; padding: 0; overflow: hidden; background: transparent; }}
  .txt {{
    position: absolute; {pos} left: 0; right: 0; text-align: center;
    font-family: {font};
    font-size: {size}; font-weight: 800; letter-spacing: {ls};
    color: {color};
    text-shadow: 0 3px 16px rgba(0,0,0,0.98), 0 1px 4px rgba(0,0,0,1);
  }}
</style></head><body><div class="txt">{text}</div></body></html>
"""
            hpath = os.path.abspath(os.path.join(args.out_dir, f"{name}.html"))
            ppath = os.path.abspath(os.path.join(args.out_dir, f"{name}.png"))
            with open(hpath, "w", encoding="utf-8") as hf:
                hf.write(doc)
            file_url = "file:///" + hpath.replace("\\", "/").replace(" ", "%20")
            cmd = [
                browser, "--headless", "--disable-gpu",
                f"--user-data-dir={tmp_profile}",
                "--default-background-color=00000000",
                f"--window-size={args.width},{args.height}",
                f"--screenshot={ppath}",
                file_url,
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            if not os.path.isfile(ppath):
                print(f"FAIL: {ppath} not generated", file=sys.stderr)
                sys.exit(1)
            dim = "unknown"
            if ffprobe:
                r = subprocess.run(
                    [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", ppath],
                    stdout=subprocess.PIPE, text=True,
                )
                dim = (r.stdout or "").strip()
            print(f"[OK] {name}.png  {dim}  {os.path.getsize(ppath)}B")
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)


if __name__ == "__main__":
    main()
