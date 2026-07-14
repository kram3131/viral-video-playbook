# Viral Talking-Head Video Playbook (Fully Free)

Turn one raw vertical talking-head clip into a captioned, b-rolled, cut-down social
video. No paid services and no uploads. The only external call is free Pexels stock
*search* (text queries only, never your video). Built to be run by an autonomous
agent on Windows / PowerShell, but works on macOS and Linux too.

**What it does**
- Word-by-word captions (active word highlighted), auto-fit to the frame
- B-roll cutaways matched to what the speaker says (free Pexels stock or your own images)
- Text hero cards (location tags, callouts) with fade in/out
- Optional cutting to a tighter length (drop the boring parts, keep the story)

**Free stack:** faster-whisper (transcription) + Pillow (captions/cards) + ffmpeg
(compositing) + Pexels (stock).

## Start here
Read **[PLAYBOOK.md](PLAYBOOK.md)** and follow it in order. It has one-time setup,
a 7-step pipeline, the rules for the creative choices, verification gates, and a
troubleshooting table.

## Quickstart (after setup in PLAYBOOK.md Section 1)
```powershell
python scripts/transcribe.py                 # -> build/sentences.txt (read it)
Copy-Item config.example.json config.json    # set source/output/keep_ranges
python scripts/build_base.py                 # -> build/sentences_base.txt (read it)
# set broll + card timings in config.json from sentences_base.txt
python scripts/fetch_broll.py                # -> build/broll/*
python scripts/caption_gen.py                # -> build/caption.mov
python scripts/compose.py                    # -> output.mp4
python scripts/verify.py                      # -> build/verify/*.jpg (eyeball, then ship)
```

## Layout
```
PLAYBOOK.md            the full SOP
config.example.json    worked example (copy to config.json)
.env.example           Pexels key template (copy to .env)
requirements.txt       faster-whisper, pillow
scripts/               transcribe, build_base, caption_gen, fetch_broll, compose, verify, lib
```

## Notes
- Needs a **full** ffmpeg build (with the ProRes encoder). See PLAYBOOK.md Section 1.
- Get a free Pexels API key at https://www.pexels.com/api/ and put it in `.env`.
- `.env`, `build/`, and video files are gitignored so nothing sensitive is committed.
