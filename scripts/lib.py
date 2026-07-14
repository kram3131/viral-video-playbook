#!/usr/bin/env python3
"""Shared helpers for the viral-video pipeline. Windows / macOS / Linux."""
import json, os, sys, subprocess, platform

def load_config(path="config.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def font_path(kind="black"):
    """Resolve a heavy sans font across OSes. kind: black | bold | regular."""
    candidates = {
        "black": [
            r"C:\Windows\Fonts\ariblk.ttf",                              # Windows Arial Black
            "/System/Library/Fonts/Supplemental/Arial Black.ttf",       # macOS
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",     # Linux
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        ],
        "bold": [
            r"C:\Windows\Fonts\arialbd.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
        "regular": [
            r"C:\Windows\Fonts\arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ],
    }
    for p in candidates[kind]:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(
        f"No '{kind}' font found. Install a heavy sans (Arial Black / DejaVu) "
        f"or set an explicit path in config.json -> 'font_black'."
    )

def ffmpeg(args, check=True):
    """Run ffmpeg quietly. args: list of strings after 'ffmpeg -y -v error'."""
    cmd = ["ffmpeg", "-y", "-v", "error"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.stderr.write("FFMPEG ERROR:\n" + r.stderr[-4000:] + "\n")
        raise SystemExit(1)
    return r

def ffprobe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nokey=1:noprint_wrappers=1", path],
        capture_output=True, text=True)
    return float(r.stdout.strip())

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def workdir(cfg):
    d = cfg.get("work_dir", "build")
    os.makedirs(d, exist_ok=True)
    return d
