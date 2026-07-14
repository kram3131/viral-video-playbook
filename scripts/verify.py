#!/usr/bin/env python3
"""
Extract still frames from the final video so the agent (or a human) can eyeball
b-roll placement, caption sync, and card positions. Writes build/verify/*.jpg.
Usage:  python scripts/verify.py [t1 t2 t3 ...]   (seconds; defaults to spread)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir, ffmpeg, ffprobe_duration

def main():
    cfg = load_config(); wd = workdir(cfg)
    out = cfg["output"]
    vdir = os.path.join(wd, "verify"); os.makedirs(vdir, exist_ok=True)
    dur = ffprobe_duration(out)
    if len(sys.argv) > 1:
        times = [float(x) for x in sys.argv[1:]]
    else:
        times = [round(dur * f, 1) for f in (0.03, 0.2, 0.4, 0.6, 0.8, 0.97)]
    # also sample the midpoint of every b-roll window (best place to check placement)
    for item in cfg.get("broll", []):
        times.append(round((item["t0"] + item["t1"]) / 2, 1))
    for t in sorted(set(times)):
        if 0 <= t < dur:
            ffmpeg(["-ss", str(t), "-i", out, "-frames:v", "1",
                    os.path.join(vdir, f"t{t:06.1f}.jpg")])
    print(f"Wrote frames to {vdir}  (open them to check b-roll + captions)")

if __name__ == "__main__":
    main()
