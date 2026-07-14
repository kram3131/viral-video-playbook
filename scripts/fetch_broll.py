#!/usr/bin/env python3
"""
Download matched b-roll from Pexels (free) for each config.broll entry that
has "queries". Entries with a "file" (your own image/video) are skipped.
Saves vertical clips to build/broll/<name>.mp4 (or .png passthrough).
Requires PEXELS_API_KEY in .env (get a free key at https://www.pexels.com/api/).
Usage:  python scripts/fetch_broll.py
"""
import json, os, sys, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import load_config, workdir

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

def read_env_key():
    if os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            line = line.strip()
            if line.startswith("PEXELS_API_KEY="):
                return line.split("=", 1)[1].strip()
    return os.environ.get("PEXELS_API_KEY", "")

def search(key, q, n=10):
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": q, "orientation": "portrait", "per_page": n})
    req = urllib.request.Request(url, headers={"Authorization": key, "User-Agent": UA})
    return json.load(urllib.request.urlopen(req, timeout=30))

def download(url, out):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r, open(out, "wb") as f:
        f.write(r.read())

def pick_file(v, target_h):
    fs = [f for f in v["video_files"] if f.get("height", 0) >= f.get("width", 1)]
    fs.sort(key=lambda f: (abs(f["height"] - target_h), f["width"] * f["height"]))
    return fs[0] if fs else None

def main():
    cfg = load_config(); wd = workdir(cfg)
    bdir = os.path.join(wd, "broll"); os.makedirs(bdir, exist_ok=True)
    key = read_env_key()
    if not key:
        raise SystemExit("No PEXELS_API_KEY in .env or environment.")
    credits = []
    for item in cfg.get("broll", []):
        name = item["name"]
        if item.get("file"):
            print(f"{name}: using local file {item['file']} (skip download)"); continue
        chosen = None
        for q in item["queries"]:
            data = search(key, q)
            vids = [v for v in data.get("videos", [])
                    if v.get("height", 0) >= v.get("width", 1) and v.get("duration", 0) >= 4]
            if vids:
                v = vids[0]; f = pick_file(v, cfg["height"])
                if f: chosen = (q, v, f); break
        if not chosen:
            print(f"!! {name}: NO result for queries {item['queries']}"); continue
        q, v, f = chosen
        out = os.path.join(bdir, name + ".mp4"); download(f["link"], out)
        print(f"{name}: '{q}' -> pexels#{v['id']} {f['width']}x{f['height']} by {v['user']['name']}")
        credits.append({"name": name, "pexels_id": v["id"],
                        "author": v["user"]["name"], "url": v["url"]})
    with open(os.path.join(bdir, "credits.json"), "w", encoding="utf-8") as fp:
        json.dump(credits, fp, indent=2)
    print(f"Saved {bdir}/credits.json")

if __name__ == "__main__":
    main()
