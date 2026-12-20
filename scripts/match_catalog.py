#!/usr/bin/env python3
"""Match the videos in data/videos.json to a re:Invent 2026 session catalog.

The catalog is the ListSessions output of the AWS Events API, which needs a
registered attendee's sign-in, so it is not stored in this repo. Pass the path
to your own download. This writes data/catalog_matches.json with, per video:
the catalog session code, session type, speaker names, topics, areas of
interest and AWS services used. It never
copies the catalog's abstracts.

Usage: python3 scripts/match_catalog.py path/to/reinvent2026-sessions.json
"""
import difflib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def base(code):
    return re.sub(r"-[A-Z0-9]+$", "", (code or "").upper())


def norm(title):
    t = re.sub(r"\(sponsored by [^)]*\)", "", title.lower())
    return re.sub(r"[^a-z0-9]", "", t)


def names(items):
    return [x.get("name", "") if isinstance(x, dict) else str(x) for x in items or []]


def main():
    catalog = json.load(open(sys.argv[1]))
    videos = json.load(open(os.path.join(ROOT, "data", "videos.json")))
    by_code, by_title = {}, {}
    for s in catalog:
        by_code.setdefault(base(s.get("abbreviation")), s)
        by_title.setdefault(norm(s["title"]), s)
    titles = list(by_title)

    out, how = {}, {"code": 0, "title": 0, "fuzzy": 0, "none": 0}
    for v in videos:
        s, method = None, "none"
        c = by_code.get(base(v["code"])) if v["code"] else None
        if c and difflib.SequenceMatcher(None, norm(c["title"]), norm(v["title"])).ratio() > 0.5:
            s, method = c, "code"
        elif norm(v["title"]) in by_title:
            s, method = by_title[norm(v["title"])], "title"
        else:
            close = difflib.get_close_matches(norm(v["title"]), titles, n=1, cutoff=0.85)
            if close:
                s, method = by_title[close[0]], "fuzzy"
        how[method] += 1
        if s:
            out[v["video_id"]] = {
                "catalog_code": s.get("abbreviation", ""),
                "type": s.get("type", ""),
                "speakers": [p["name"] for p in s.get("speakers", []) if p.get("name")],
                "topics": names(s.get("topics")),
                "interests": names(s.get("areasOfInterest")),
                "services": names(s.get("services")),
                "match": method,
            }
    with open(os.path.join(ROOT, "data", "catalog_matches.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, sort_keys=True)
    print(f"Matched {len(out)} of {len(videos)} videos: {how}")


if __name__ == "__main__":
    main()
