#!/usr/bin/env python3
"""
Transcribe a media file to word-level timestamps using faster-whisper.
Outputs:
  build/words.json      normalized: [{"start":s,"end":s,"text":" word"}, ...]
  build/sentences.txt   human-readable sentence list with start-end times
Usage:  python scripts/transcribe.py [media_file]
        (defaults to config.json -> "source")
"""
import json, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir

def main():
    cfg = load_config()
    wd = workdir(cfg)
    media = sys.argv[1] if len(sys.argv) > 1 else cfg["source"]
    model_name = cfg.get("whisper_model", "base.en")

    from faster_whisper import WhisperModel
    print(f"Loading whisper model '{model_name}' (first run downloads it)...")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    print(f"Transcribing {media} ...")
    segments, info = model.transcribe(media, word_timestamps=True, vad_filter=False)

    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                words.append({"start": round(w.start, 3),
                              "end": round(w.end, 3),
                              "text": w.word})   # w.word KEEPS leading space
    out = os.path.join(wd, "words.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=1)
    print(f"Wrote {out}  ({len(words)} words)")

    # sentence list for planning cuts / b-roll placement
    sents = []
    cur, start = "", None
    for w in words:
        t = w["text"]
        if start is None and t.strip():
            start = w["start"]
        cur += t
        if re.search(r"[.!?]", t):
            sents.append((start, w["end"], cur.strip()))
            cur, start = "", None
    if cur.strip():
        sents.append((start, words[-1]["end"], cur.strip()))
    sp = os.path.join(wd, "sentences.txt")
    with open(sp, "w", encoding="utf-8") as f:
        for s, e, txt in sents:
            f.write(f"{s:7.2f} - {e:7.2f}  ({e-s:4.1f}s)  {txt}\n")
    print(f"Wrote {sp}  ({len(sents)} sentences) -- read this to plan keep_ranges & b-roll")

if __name__ == "__main__":
    main()
