#!/usr/bin/env python3
"""
Final assembly: base + b-roll cutaways + caption layer (on top) + text cards.
Reads config.json (broll[].t0/t1, cards[]) and build/{base.mp4,caption.mov,broll/*}.
A b-roll entry may use a downloaded clip (build/broll/<name>.mp4) or a still
image ("file": "myimg.png") which is Ken-Burns zoomed into a clip automatically.
Outputs config.output.
Usage:  python scripts/compose.py
"""
import os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir, font_path, ffmpeg, ffprobe_duration
from PIL import Image, ImageDraw, ImageFont

def make_card_png(path, text, fsize, W):
    font = ImageFont.truetype(font_path("black"), fsize)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    px, py = 34, 22
    img = Image.new("RGBA", (min(tw+px*2, W-20), th+py*2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, img.width-1, img.height-1], radius=18, fill=(0, 0, 0, 170))
    d.text((px-bb[0], py-bb[1]), text, font=font, fill=(255, 255, 255, 255))
    img.save(path)

def still_to_clip(img, out, W, H, dur=3.0):
    """Ken-Burns a still image into a WxH clip with a slow push-in."""
    vf = (f"scale={int(W*1.5)}:{int(H*1.5)}:force_original_aspect_ratio=increase,"
          f"crop={int(W*1.5)}:{int(H*1.5)},"
          f"zoompan=z='min(zoom+0.0006,1.10)':d={int(dur*30)}:"
          f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30,"
          f"trim=duration={dur},setsar=1,format=yuv420p")
    ffmpeg(["-i", img, "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]",
            "-r", "30", "-frames:v", str(int(dur*30)),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", out])

def main():
    cfg = load_config(); wd = workdir(cfg)
    W, H = cfg["width"], cfg["height"]
    base = os.path.join(wd, "base.mp4")
    cap = os.path.join(wd, "caption.mov")
    bdir = os.path.join(wd, "broll")

    # resolve each b-roll to a clip path
    broll = []
    for item in cfg.get("broll", []):
        if item.get("file"):
            src = item["file"]
            if src.lower().endswith((".png", ".jpg", ".jpeg")):
                clip = os.path.join(wd, f"broll_{item['name']}.mp4")
                still_to_clip(src, clip, W, H, item.get("dur", 3.0))
            else:
                clip = src
        else:
            clip = os.path.join(bdir, item["name"] + ".mp4")
        if os.path.exists(clip):
            broll.append((clip, item["t0"], item["t1"]))
        else:
            print(f"  (skip {item['name']}: {clip} missing)")

    # cards -> pngs
    cards = []
    for i, card in enumerate(cfg.get("cards", [])):
        p = os.path.join(wd, f"card_{i}.png")
        make_card_png(p, card["text"], card.get("size", 44), W)
        cards.append((p, card["t0"], card["t1"], card.get("y", 150)))

    inputs = ["-i", base, "-i", cap]
    for clip, _, _ in broll: inputs += ["-i", clip]
    for p, t0, t1, y in cards:
        inputs += ["-loop", "1", "-t", f"{round(t1-t0,3)}", "-i", p]

    fc, cur, idx = [], "0:v", 2
    for (clip, t0, t1) in broll:
        fc.append(f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H},setpts=PTS-STARTPTS+{t0}/TB,format=yuv420p[b{idx}];")
        fc.append(f"[{cur}][b{idx}]overlay=eof_action=pass:enable='between(t,{t0},{t1})'[v{idx}];")
        cur = f"v{idx}"; idx += 1
    fc.append(f"[{cur}][1:v]overlay=0:0[capd];"); cur = "capd"   # captions ON TOP of b-roll
    for k, (p, t0, t1, y) in enumerate(cards):
        dur = round(t1-t0, 3); fo = round(dur-0.22, 3)
        fc.append(f"[{idx}:v]format=rgba,fade=t=in:st=0:d=0.22:alpha=1,"
                  f"fade=t=out:st={fo}:d=0.22:alpha=1,setpts=PTS-STARTPTS+{t0}/TB[c{k}];")
        fc.append(f"[{cur}][c{k}]overlay=x=(W-w)/2:y={y}:enable='between(t,{t0},{t1})'[o{k}];")
        cur = f"o{k}"; idx += 1

    out = cfg["output"]
    ffmpeg(inputs + ["-filter_complex", "".join(fc).rstrip(";"), "-map", f"[{cur}]",
                     "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                     "-movflags", "+faststart", out])
    print(f"Wrote {out}  ({ffprobe_duration(out):.2f}s)")

if __name__ == "__main__":
    main()
