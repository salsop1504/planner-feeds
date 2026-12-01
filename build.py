#!/usr/bin/env python3
"""Convert a raw X get_users_posts result (file) into nwsatlanta.json (ffp-xfeed/1), then commit+push."""
import json, re, sys, subprocess, datetime, os
OWN = "590412316"
src = open(sys.argv[1]).read()
raw = None
for line in src.splitlines():
    line = line.strip()
    if line.startswith("{") and '"data"' in line or line.startswith('{"meta"'):
        raw = json.loads(line); break
if raw is None:
    raw = json.loads(src[src.index("{"):src.rindex("}")+1])
media = {m["media_key"]: m for m in raw.get("includes", {}).get("media", [])}
posts = []
for p in raw.get("data", []):
    text = (p.get("note_post") or {}).get("text") or p.get("text", "")
    text = re.sub(r"\s*https://t\.co/\w+", "", text).strip()
    imgs = []
    for k in (p.get("attachments") or {}).get("media_keys", []):
        m = media.get(k)
        if not m: continue
        url = m.get("url") or m.get("preview_image_url")
        if url:
            imgs.append({"url": url, "alt": m.get("alt_text", ""), "w": m.get("width"), "h": m.get("height"), "kind": m.get("type")})
    rid = p.get("in_reply_to_user_id")
    posts.append({"id": p["id"], "time": p["created_at"].replace(".000Z", "Z"), "text": text,
                  "url": f"https://x.com/NWSAtlanta/status/{p['id']}", "reply": bool(rid and rid != OWN), "images": imgs})
posts.sort(key=lambda x: x["time"], reverse=True)
out = {"schema": "ffp-xfeed/1", "handle": "NWSAtlanta", "name": "NWS Atlanta",
       "avatar": "https://pbs.twimg.com/profile_images/876443869071773696/niY9zHK7_bigger.jpg",
       "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "posts": posts}
here = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(here, "nwsatlanta.json")
old = json.load(open(path)).get("posts") if os.path.exists(path) else None
json.dump(out, open(path, "w"), indent=1)
os.chdir(here)
subprocess.run(["git", "pull", "-q", "--rebase"], check=False)
subprocess.run(["git", "add", "nwsatlanta.json", "build.py"], check=True)
msg = "Update NWS Atlanta feed" if old != posts else "Refresh timestamp"
if old == posts:
    print(f"No new posts ({len(posts)} in file); not pushing."); sys.exit(0)
subprocess.run(["git", "commit", "-q", "-m", msg], check=True)
subprocess.run(["git", "push", "-q"], check=True)
print(f"Pushed {len(posts)} posts")
