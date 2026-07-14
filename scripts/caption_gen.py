#!/usr/bin/env python3
"""
Build a transparent word-highlight caption layer (clipify-style) from
normalized word timestamps. Emits build/caption.mov (ProRes4444, alpha).
Reads config.json -> caption{...}, corrections_single, corrections_phrase.
Uses build/words_base.json (produced by build_base.py).
Usage:  python scripts/caption_gen.py
"""
import json, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir, font_path, hex_rgb
from PIL import Image, ImageDraw, ImageFont

def main():
    cfg = load_config()
    wd = workdir(cfg)
    c = cfg.get("caption", {})
    W, H = cfg["width"], cfg["height"]
    BASE_SIZE = c.get("base_size", 54)
    MAXLINEW = c.get("max_line_width", int(W * 0.83))
    MAXW = c.get("words_per_line", 3)
    CAP_Y = c.get("y_center", int(H * 0.79))
    YELLOW = hex_rgb(c.get("highlight_hex", "#FFE84D")) + (255,)
    WHITE = (255, 255, 255, 255)
    FONT_PATH = cfg.get("font_black") or font_path("black")
    capdir = os.path.join(wd, "cap"); os.makedirs(capdir, exist_ok=True)

    _fc = {}
    def font_at(sz):
        if sz not in _fc: _fc[sz] = ImageFont.truetype(FONT_PATH, sz)
        return _fc[sz]
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    def fit_font(line):
        sz = BASE_SIZE
        while sz > 30:
            f = font_at(sz)
            sp = dummy.textlength(" ", font=f)
            w = sum(dummy.textlength(x[2], font=f) for x in line) + sp * (len(line) - 1)
            if w <= MAXLINEW: break
            sz -= 2
        return font_at(sz)

    words_raw = json.load(open(os.path.join(wd, "words_base.json"), encoding="utf-8"))

    # normalize -> [start, end, DISPLAY(upper), sentence_break]; merge subword continuations
    words = []
    for wobj in words_raw:
        raw = wobj["text"]; tok = raw.strip()
        if not tok: continue
        if all(ch in ".,!?;:-—…" for ch in tok):
            if words and any(ch in ".!?" for ch in tok): words[-1][3] = True
            continue
        lead = raw[:1].isspace()
        clean = tok.strip(".,!?;:\"'").upper()
        if not clean: continue
        if not lead and words:
            words[-1][2] += clean; words[-1][1] = wobj["end"]
        else:
            words.append([wobj["start"], wobj["end"], clean, False])

    # corrections (fix whisper mishears)
    for w in words:
        if w[2] in cfg.get("corrections_single", {}):
            w[2] = cfg["corrections_single"][w[2]]
    for seqfrom, seqto in cfg.get("corrections_phrase", []):
        seqfrom = [s.upper() for s in seqfrom]; seqto = [s.upper() for s in seqto]
        i = 0
        while i <= len(words) - len(seqfrom):
            if [words[i+k][2] for k in range(len(seqfrom))] == seqfrom:
                t0 = words[i][0]; t1 = words[i+len(seqfrom)-1][1]; brk = words[i+len(seqfrom)-1][3]
                span = (t1 - t0) / len(seqto)
                words[i:i+len(seqfrom)] = [[t0+j*span, t0+(j+1)*span, seqto[j],
                                            brk if j == len(seqto)-1 else False]
                                           for j in range(len(seqto))]
                i += len(seqto)
            else:
                i += 1

    SEGD = round(max(w[1] for w in words), 3)   # caption timeline length

    # group into lines
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= MAXW or w[3]:
            lines.append(cur); cur = []
    if cur: lines.append(cur)

    def render(fname, line, active):
        font = fit_font(line)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
        sp = dummy.textlength(" ", font=font)
        widths = [dummy.textlength(w[2], font=font) for w in line]
        total = sum(widths) + sp * (len(line) - 1)
        x = (W - total) / 2; xs = []
        for wd in widths: xs.append(x); x += wd + sp
        asc, desc = font.getmetrics(); th = asc + desc
        dr.rounded_rectangle([xs[0]-26, CAP_Y-th/2-16, xs[0]+total+26, CAP_Y+th/2+16],
                             radius=20, fill=(0, 0, 0, 170))
        for i, w in enumerate(line):
            dr.text((xs[i], CAP_Y-th/2), w[2], font=font, fill=(YELLOW if i == active else WHITE))
        img.save(os.path.join(capdir, fname + ".png"))

    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(os.path.join(capdir, "blank.png"))
    flat = []
    for line in lines:
        for i, w in enumerate(line):
            flat.append((w[0], line, i))
    flat.sort(key=lambda x: x[0])
    timeline, n = [], 0
    for j, (start, line, ai) in enumerate(flat):
        end = flat[j+1][0] if j+1 < len(flat) else SEGD
        if end <= start: continue
        render(f"w{n:04d}", line, ai)
        timeline.append((start, round(end-start, 3), f"w{n:04d}")); n += 1

    concat = os.path.join(capdir, "concat.txt")
    with open(concat, "w", encoding="utf-8") as f:
        if timeline and timeline[0][0] > 0.05:
            f.write(f"file 'blank.png'\nduration {round(timeline[0][0],3)}\n")
        for s, d, fn in timeline:
            f.write(f"file '{fn}.png'\nduration {d}\n")
        f.write(f"file '{timeline[-1][2]}.png'\n")

    out = os.path.join(wd, "caption.mov")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", concat, "-r", "30", "-c:v", "prores_ks", "-profile:v", "4444",
                    "-pix_fmt", "yuva444p10le", out], check=True)
    print(f"Wrote {out}  (words={len(words)} lines={len(lines)} states={len(timeline)})")

if __name__ == "__main__":
    main()
