#!/usr/bin/env python3
"""Find re:Invent 2026 session recordings on the AWS Events YouTube channel.

The 2026 uploads have plain titles (no "AWS re:Invent 2026 - ... (CODE)"
pattern like earlier years), but every one carries YouTube tags such as
"#awsreinvent2026", the session code ("con408") and the level
("400 – expert"). This script reads the channel's uploads through the
YouTube Data API v3 and keeps the videos tagged #awsreinvent2026.

A full run costs roughly 50 of the API's 10,000 free daily quota units.

API key: set YOUTUBE_API_KEY, or put the key alone in ~/.config/youtube-api-key
Usage:   python3 scripts/fetch_videos.py [--since 2026-11-15]
Writes:  data/videos.json
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HANDLE = "@AWSEventsChannel"
EVENT_TAG = "#awsreinvent2026"
API = "https://www.googleapis.com/youtube/v3"
KEY_FILE = os.path.expanduser("~/.config/youtube-api-key")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEOS = os.path.join(ROOT, "data", "videos.json")

CODE_RE = re.compile(r"^[a-z]{2,4}\d{2,3}(?:-[a-z0-9]+)?$")
LEVEL_RE = re.compile(r"^(\d)00\s*[–-]\s*(.+)$")
DUR_RE = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def api_key():
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key and os.path.exists(KEY_FILE):
        key = open(KEY_FILE).read().strip()
    if not key:
        sys.exit(f"No API key: set YOUTUBE_API_KEY or save the key to {KEY_FILE}")
    return key


def call(endpoint, key, **params):
    url = f"{API}/{endpoint}?" + urllib.parse.urlencode({**params, "key": key})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if e.code >= 500 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            # Never print the URL: it contains the key.
            try:
                msg = json.loads(body)["error"]["message"]
            except Exception:
                msg = body[:300]
            sys.exit(f"YouTube API error {e.code} on {endpoint}: {msg}")


def uploads_playlist(key):
    d = call("channels", key, part="contentDetails", forHandle=HANDLE)
    return d["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]


def recent_ids(key, playlist, since):
    ids, token = [], None
    while True:
        params = {"part": "contentDetails", "playlistId": playlist, "maxResults": 50}
        if token:
            params["pageToken"] = token
        d = call("playlistItems", key, **params)
        stop = False
        for it in d.get("items", []):
            published = it["contentDetails"].get("videoPublishedAt", "")
            if published and published[:10] < since:
                stop = True  # uploads are newest-first
                continue
            ids.append(it["contentDetails"]["videoId"])
        token = d.get("nextPageToken")
        if stop or not token:
            return ids


def details(key, ids):
    for i in range(0, len(ids), 50):
        d = call("videos", key, part="snippet,contentDetails", id=",".join(ids[i:i + 50]))
        yield from d.get("items", [])


def minutes(iso):
    m = DUR_RE.fullmatch(iso or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return round(h * 60 + mi + s / 60)


def parse(v):
    sn = v["snippet"]
    tags = [t.strip() for t in sn.get("tags", [])]
    low = [t.lower() for t in tags]
    codes = [t.upper() for t in low if CODE_RE.match(t)]
    level = next((f"{m.group(1)}00 – {m.group(2).strip().title()}" for t in low if (m := LEVEL_RE.match(t))), "")
    other = [t for t in tags if not t.startswith("#") and not CODE_RE.match(t.lower()) and not LEVEL_RE.match(t.lower())]
    return {
        "code": codes[0] if codes else "",
        "title": sn["title"],
        "level": level,
        "video_id": v["id"],
        "url": f"https://www.youtube.com/watch?v={v['id']}",
        "published": sn.get("publishedAt", "")[:10],
        "duration_min": minutes(v.get("contentDetails", {}).get("duration")),
        "tags": other,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-15", help="ignore uploads published before this date")
    args = ap.parse_args()
    key = api_key()

    ids = recent_ids(key, uploads_playlist(key), args.since)
    print(f"{len(ids)} uploads since {args.since}", file=sys.stderr)
    rows = [parse(v) for v in details(key, ids)
            if EVENT_TAG in [t.lower() for t in v["snippet"].get("tags", [])]]
    # AWS occasionally uploads the same session twice: keep the newest upload.
    newest = {}
    for v in sorted(rows, key=lambda v: v["published"]):
        newest[(v["code"], v["title"]) if v["code"] else v["video_id"]] = v
    rows = sorted(newest.values(), key=lambda v: (v["code"] or "ZZZ", v["title"]))

    os.makedirs(os.path.dirname(VIDEOS), exist_ok=True)
    with open(VIDEOS, "w") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    print(f"{len(rows)} re:Invent 2026 videos saved to data/videos.json", file=sys.stderr)


if __name__ == "__main__":
    main()
