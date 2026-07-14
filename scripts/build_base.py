#!/usr/bin/env python3
"""
Build the base video: scale (+ optional cut) the source to WxH with audio,
then RE-TRANSCRIBE the base so caption timings match the cut timeline.
Reads config.json -> source, width, height, keep_ranges, whisper_model.
  keep_ranges: [] = use whole video;  [[s,e],[s,e],...] = keep only those ranges (concatenated)
Outputs:
  build/base.mp4
  build/words_base.json     (word timings on the base timeline)
  build/sentences_base.txt  (plan b-roll windows against THIS)
Usage:  python scripts/build_base.py
"""
import json, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir, ffmpeg, ffprobe_duration

def main():
    cfg = load_config()
    wd = workdir(cfg)
    W, H = cfg["width"], cfg["height"]
    src = cfg["source"]
    ranges = cfg.get("keep_ranges", [])
    base = os.path.join(wd, "base.mp4")

    scale = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:flags=lanczos"
    if not ranges:
        ffmpeg(["-i", src, "-vf", scale, "-c:v", "libx264", "-preset", "medium",
                "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", base])
    else:
        parts, concat = [], ""
        for i, (s, e) in enumerate(ranges):
            parts.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}];"
                         f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS[a{i}];")
            concat += f"[v{i}][a{i}]"
        n = len(ranges)
        fc = "".join(parts) + f"{concat}concat=n={n}:v=1:a=1[vc][a];[vc]{scale}[vs]"
        ffmpeg(["-i", src, "-filter_complex", fc, "-map", "[vs]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", base])
    print(f"Wrote {base}  ({ffprobe_duration(base):.2f}s)")

    # re-transcribe the base
    from faster_whisper import WhisperModel
    model = WhisperModel(cfg.get("whisper_model", "base.en"), device="cpu", compute_type="int8")
    segments, _ = model.transcribe(base, word_timestamps=True, vad_filter=False)
    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                words.append({"start": round(w.start, 3), "end": round(w.end, 3), "text": w.word})
    with open(os.path.join(wd, "words_base.json"), "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=1)

    sents, cur, start = [], "", None
    for w in words:
        if start is None and w["text"].strip():
            start = w["start"]
        cur += w["text"]
        if re.search(r"[.!?]", w["text"]):
            sents.append((start, w["end"], cur.strip())); cur, start = "", None
    if cur.strip():
        sents.append((start, words[-1]["end"], cur.strip()))
    with open(os.path.join(wd, "sentences_base.txt"), "w", encoding="utf-8") as f:
        for s, e, txt in sents:
            f.write(f"{s:7.2f} - {e:7.2f}  ({e-s:4.1f}s)  {txt}\n")
    print(f"Wrote build/words_base.json and build/sentences_base.txt")

if __name__ == "__main__":
    main()
