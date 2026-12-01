#!/usr/bin/env python3
"""Convert a raw X get_users_posts result (file) into nwsatlanta.json (ffp-xfeed/1), then commit+push.
Also renders X's official dark embed of each new non-reply post to posts/<id>.png (render.js, headless Chrome) and adds
`image` (raw.githubusercontent URL) to the post. Images of posts that are no longer listed are deleted."""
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
os.chdir(here)
RAW = "https://raw.githubusercontent.com/salsop1504/planner-feeds/main/posts/"
PD = os.path.join(here, "posts"); os.makedirs(PD, exist_ok=True)
def have(i): return os.path.exists(os.path.join(PD, i + ".png")) and os.path.getsize(os.path.join(PD, i + ".png")) > 5000
need = [p["id"] for p in posts if not p["reply"] and not have(p["id"])]
if need:
    if not os.path.isdir(os.path.join(here, "node_modules", "puppeteer-core")):
        subprocess.run(["npm", "install", "--silent", "--no-audit", "--no-fund"], check=False)
    try:
        r = subprocess.run(["node", "render.js", PD] + need, capture_output=True, text=True, timeout=60 + 40 * len(need))
        print(r.stdout.strip(), r.stderr.strip()[-300:])
    except Exception as e:
        print("render failed:", e)
for p in posts:
    if have(p["id"]): p["image"] = RAW + p["id"] + ".png"
keep = {p["id"] + ".png" for p in posts}
for f in os.listdir(PD):
    if f.endswith(".png") and f not in keep: os.remove(os.path.join(PD, f)); print("pruned", f)
path = os.path.join(here, "nwsatlanta.json")
old = json.load(open(path)).get("posts") if os.path.exists(path) else None
json.dump(out, open(path, "w"), indent=1)
subprocess.run(["git", "pull", "-q", "--rebase"], check=False)
subprocess.run(["git", "add", "-A", "nwsatlanta.json", "build.py", "render.js", "package.json", "package-lock.json", ".gitignore", "posts"], check=True)
if old == posts:
    print(f"No new posts ({len(posts)} in file); not pushing."); sys.exit(0)
subprocess.run(["git", "commit", "-q", "-m", "Update NWS Atlanta feed"], check=True)
subprocess.run(["git", "push", "-q"], check=True)
print(f"Pushed {len(posts)} posts")
