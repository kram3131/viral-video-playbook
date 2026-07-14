# Viral Talking-Head Video Playbook (Fully Free)

A step-by-step, agent-runnable procedure for turning ONE raw vertical talking-head
video into a captioned, b-rolled, cut-down social video. No paid services, no
uploads, no accounts except a free Pexels API key. Runs on Windows via PowerShell.

This kit was reverse-engineered from a working macOS pipeline and generalized so a
Hermes agent can run it end to end. Follow it in order. Each phase has a **GATE**:
do not proceed until the gate passes.

---

## 0. What this produces

Input: one vertical (9:16) talking-head clip with clear speech (e.g. `input.mp4`).

Output: a 720x1280 MP4 with
- **word-by-word captions** (white text, active word highlighted yellow, black pill)
- **b-roll cutaways** that match what the speaker is saying
- **text hero cards** (location tags, callouts) that fade in/out
- optional **cutting** to a tighter length (drop the boring parts)

Everything is free: transcription (faster-whisper), captions/cards (Pillow),
compositing (ffmpeg), b-roll (Pexels free stock or your own images).

---

## 1. One-time setup (run once per machine)

Open **PowerShell** and run each block. If a command says "already installed,"
that is fine.

### 1a. Install ffmpeg (must be a FULL build) and Python
```powershell
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
```
Close and reopen PowerShell so PATH updates. **GATE 1a:** both commands print a version:
```powershell
ffmpeg -version
python --version
```
If `ffmpeg` is "not recognized," restart PowerShell; if still missing, install
manually from https://www.gyan.dev/ffmpeg/builds/ (the `full` build) and add its
`bin` folder to PATH.

### 1b. Install the Python libraries
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
`faster-whisper` downloads its speech model on first use (a few hundred MB, once).

### 1c. Get a free Pexels API key
1. Go to https://www.pexels.com/api/ and sign in (free).
2. Copy your API key.
3. Copy `.env.example` to `.env` and paste the key after `PEXELS_API_KEY=`.
```powershell
Copy-Item .env.example .env
notepad .env    # paste the key, save, close
```
**GATE 1c:** `.env` contains a long key with no quotes and no spaces.

> If you cannot get a Pexels key, you can still run everything: give every b-roll
> entry a local `"file"` (your own image/video) instead of `"queries"`, and skip
> `fetch_broll.py`.

---

## 2. Project layout

Put ONE job in its own folder. Copy the `scripts/` folder, `config.example.json`,
`.env`, and `requirements.txt` into it, then drop your video in as `input.mp4`.
```
my_job/
  input.mp4              <- your raw talking-head clip
  .env                   <- your Pexels key
  config.json            <- you create this from config.example.json
  scripts/               <- lib.py, transcribe.py, build_base.py, caption_gen.py,
                            fetch_broll.py, compose.py, verify.py
  build/                 <- created automatically (intermediate files)
```
Run every command from inside `my_job/`.

---

## 3. The pipeline (run in this exact order)

### Step 1 — Transcribe the original (for planning)
```powershell
python scripts/transcribe.py
```
Produces `build/words.json` and `build/sentences.txt`.
**GATE 1:** open `build/sentences.txt`. It should read like clean sentences with
timestamps. If it is gibberish, the audio is bad or the wrong file was used. Stop.

### Step 2 — Create `config.json`
Copy the example and edit it (see Section 4 for how to fill each field):
```powershell
Copy-Item config.example.json config.json
notepad config.json
```
At minimum set `source`, `output`, and `keep_ranges` (use `[]` for the whole video).
You will refine `broll` and `cards` timings in Step 4.

### Step 3 — Build the base (cut + scale + re-transcribe)
```powershell
python scripts/build_base.py
```
Produces `build/base.mp4`, `build/words_base.json`, `build/sentences_base.txt`.
**GATE 3:** `build/base.mp4` plays, is 720x1280, and its duration is roughly what you
expected. **If you cut anything, from now on use `build/sentences_base.txt` for all
timings** (the timeline shifted).

### Step 4 — Set b-roll and card timings, then fetch b-roll
Open `build/sentences_base.txt`. For each b-roll cutaway and each hero card, find the
line it should sit over and copy its timestamp into `config.json` (`t0`/`t1`).
Rules for choosing these are in Section 4. Then download the stock:
```powershell
python scripts/fetch_broll.py
```
**GATE 4:** every b-roll entry with `queries` prints a match and lands in
`build/broll/`. If one says "NO result," change its `queries` and rerun.

### Step 5 — Generate the caption layer
```powershell
python scripts/caption_gen.py
```
Produces `build/caption.mov` (transparent). **GATE 5:** it prints a word/line/state
count greater than zero.

### Step 6 — Compose the final video
```powershell
python scripts/compose.py
```
Produces your `output` file. **GATE 6:** it prints "Wrote ... (NN.NNs)".

### Step 7 — Verify
```powershell
python scripts/verify.py
```
Writes still frames to `build/verify/`. Open them. Confirm:
- captions are readable, inside the frame, and the highlighted word matches the audio
- each b-roll clip appears over the RIGHT line
- cards are positioned well and not covering the speaker's face
If anything is off, fix `config.json` and rerun ONLY the steps affected (see Section 6).

---

## 4. How to fill in `config.json` (the agent's judgment calls)

Everything else is mechanical; these are the decisions that make it good.

### `keep_ranges` — how to cut
- `[]` keeps the whole video.
- To tighten, list the time ranges to KEEP (in ORIGINAL time from `build/sentences.txt`).
  Always cut on **sentence boundaries** (a sentence's start or end time), never
  mid-sentence, or the audio will clip a word.
- What to drop first: logistics, tangents, repetition, filler ("um", restated points),
  and long outros. Keep the hook (first 1-2 sentences), the emotional turns, and the
  payoff/ending.
- Target lengths: **Reels/TikTok 60-90s**, YouTube Shorts up to 60s, "full story"
  can run longer. Aim a little over your target; captions read fast.

### `broll` — cutaways
- One entry per cutaway. Keep each **2-3 seconds** (`t1 - t0`).
- `queries`: 2-4 short stock-search phrases, best first. Describe the SHOT, not the
  sentence ("prague night street", not "she was lost in prague"). The script picks
  the first portrait clip >= 4s that matches.
- Place a cutaway over a concrete, visual noun the speaker says (a place, an object,
  an action). Do NOT cover the most emotional face moments; leave those on the speaker.
- `"file": "yourimage.png"` uses your own still (auto Ken-Burns zoom) or your own
  `.mp4`. Great for exact shots stock does not have (a specific sign, a logo, a map).
- Timings are on the BASE timeline (`build/sentences_base.txt`). A cutaway hides the
  captions under it only if you place it early in the chain; this pipeline draws
  captions ON TOP of b-roll, so captions keep running over cutaways (good).

### `cards` — hero text
- Short, UPPERCASE, 1-4 words or a tag ("PRAGUE, CZECH REPUBLIC", "AGE 20", "3 AM").
- `y`: 150 = top band (safe, above captions). Keep cards off the speaker's eyes/mouth.
- Use sparingly (2-4 per video). They add context, not decoration.

### `corrections_single` / `corrections_phrase` — fix mishears
Whisper mishears names and phrases. After Step 5/7, if a caption word is wrong:
- one wrong word: add `"WRONG": "RIGHT"` to `corrections_single` (UPPERCASE).
- a wrong phrase: add `[["WRONG","WORDS"], ["right","words"]]` to `corrections_phrase`.
  The replacement may have a different word count; timing is redistributed.
Common examples are pre-filled (HOSTILE->HOSTEL, "FIGHTER FLIGHT"->"FIGHT OR FLIGHT").
Rerun Step 5 and Step 6 after editing corrections.

---

## 5. Verification gates (do not skip)

The single most common failure is **b-roll or captions on the wrong line** after a
cut, because the timeline shifted. The rule that prevents it:

> After `build_base.py`, ALWAYS read `build/sentences_base.txt` and set every
> `t0`/`t1` from THAT file, not the original.

`verify.py` auto-samples the midpoint of every b-roll window. Look at each: the frame
must show the intended stock clip AND a caption whose words match that moment.

---

## 6. Which steps to rerun after an edit

| You changed...                    | Rerun |
|-----------------------------------|-------|
| `keep_ranges`                     | Steps 3,4,5,6,7 (timeline changed) |
| a b-roll `queries`                | `fetch_broll.py`, then 6,7 |
| a b-roll `t0/t1` or a card        | `compose.py`, then `verify.py` |
| `corrections_*` or caption style  | `caption_gen.py`, then `compose.py`, `verify.py` |
| nothing (just re-check)           | `verify.py` |

You do NOT need to re-transcribe unless `keep_ranges` changed.

---

## 7. Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `ffmpeg not recognized` | Reopen PowerShell after install; or add ffmpeg `bin` to PATH. |
| `No 'black' font found` | Set `"font_black": "C:\\Windows\\Fonts\\ariblk.ttf"` in config.json. |
| `No PEXELS_API_KEY` | Create `.env` from `.env.example` and paste the key. |
| Pexels HTTP 403 | The script already sends a browser User-Agent; if still 403, the key is wrong/expired. Regenerate it. |
| Caption text runs off the edges | Lower `caption.max_line_width` (e.g. 560) or `base_size`; it auto-shrinks per line but the floor is 30px. |
| Captions on wrong words after a cut | You used original timestamps. Re-read `build/sentences_base.txt` and reset `t0/t1`. |
| A caption word is misheard | Add it to `corrections_single`/`corrections_phrase`, rerun Steps 5-6. |
| b-roll `NO result` | Broaden/relax the `queries` (fewer/simpler words), rerun `fetch_broll.py`. |
| `prores_ks` encoder missing | You have a minimal ffmpeg. Install the Gyan `full` build (Section 1a). |
| Video has no captions at all | `build/caption.mov` is empty (Step 5 printed 0). Check `words_base.json` is non-empty. |
| faster-whisper slow / OOM | Use `"whisper_model": "base.en"` (not "large"); it runs on CPU int8. |

---

## 8. Guardrails for the agent

- Work on a COPY of the source. Never overwrite `input.mp4`.
- Do not upload the video anywhere. This pipeline is fully local except Pexels
  *search* (which sends only your text queries, never the video).
- Pexels content is free to use; `build/broll/credits.json` records each clip's
  author and URL if you want to credit them.
- If a GATE fails, STOP and fix that step. Do not run later steps on bad input.
- Keep each b-roll cutaway short (2-3s) and never cover the speaker's key emotional
  beats. When unsure, fewer cutaways beats more.
- One job per folder. Re-running is cheap and deterministic; when in doubt, rerun the
  affected steps from Section 6.

---

## 9. Quick reference (happy path)

```powershell
# one-time: Section 1
python scripts/transcribe.py           # -> build/sentences.txt (read it)
Copy-Item config.example.json config.json ; notepad config.json   # set source/output/keep_ranges
python scripts/build_base.py           # -> build/sentences_base.txt (read it)
notepad config.json                    # set broll + cards t0/t1 from sentences_base.txt
python scripts/fetch_broll.py          # -> build/broll/*
python scripts/caption_gen.py          # -> build/caption.mov
python scripts/compose.py              # -> output.mp4
python scripts/verify.py               # -> build/verify/*.jpg  (eyeball, then ship)
```
