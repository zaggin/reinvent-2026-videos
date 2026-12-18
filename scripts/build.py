#!/usr/bin/env python3
"""Build sessions.csv, README.md, tracks/*.md and docs/index.html from data/videos.json."""
import collections
import csv
import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# re:Invent session-code prefixes. Prefixes not listed here are shown as their
# code (e.g. "WOC").
TRACKS = {
    "AIM": "AI & Machine Learning",
    "ANT": "Analytics",
    "API": "Application Integration",
    "ARC": "Architecture",
    "BIZ": "Business Applications",
    "CMP": "Compute",
    "CNS": "Serverless & Cloud Native",
    "CON": "Containers",
    "COP": "Cloud Operations",
    "DAT": "Databases",
    "DEV": "Developer Community",
    "DVT": "Developer Tools",
    "EUC": "End-User Computing",
    "HMC": "Hybrid Cloud & Multicloud",
    "INV": "Innovation Talks",
    "KEY": "Keynotes",
    "MAM": "Migration & Modernization",
    "MKT": "AWS Marketplace",
    "NET": "Networking & Content Delivery",
    "OPN": "Open Source",
    "SEC": "Security, Identity & Compliance",
    "STG": "Storage",
    "SUS": "Sustainability",
    "WPS": "Worldwide Public Sector",
    # Prefixes new in 2026, named from their videos' tags and titles
    "AMZ": "Amazon Builds on AWS",
    "AWS": "AWS Perspectives",
    "COM": "Developer Community",
    "EXS": "Executive Summit",
    "IND": "Industry Solutions",
    "PEX": "Partners",
    "SNR": "Leadership (A Leader's Guide)",
    "SUP": "Startups",
    "SVS": "Serverless",
    "TNC": "Training & Certification",
}
NO_CODE = "Other"


def track_names(rows):
    """Known prefixes get a name; an unknown one is shown as its code."""
    names = {r["prefix"]: TRACKS.get(r["prefix"], r["prefix"]) for r in rows}
    names[NO_CODE] = "Keynotes, leadership & other talks (no session code)"
    return names


def md_escape(s):
    return s.replace("|", "\\|")


def table(rows):
    out = ["| Code | Session | Level | Length | Video |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['code'] or '—'} | {md_escape(r['title'])} | {r['level'] or '—'} | "
                   f"{r['duration_min']} min | [▶ Watch]({r['url']}) |")
    return "\n".join(out)


def main():
    rows = json.load(open(os.path.join(ROOT, "data", "videos.json")))
    for r in rows:
        m = re.match(r"[A-Z]+", r["code"])
        r["prefix"] = m.group() if m else NO_CODE
    names = track_names(rows)
    for r in rows:
        r["track"] = names[r["prefix"]]
    rows.sort(key=lambda r: (r["prefix"] == NO_CODE, r["code"], r["title"]))

    # CSV
    with open(os.path.join(ROOT, "sessions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "title", "track", "level", "duration_min", "published", "url"])
        for r in rows:
            w.writerow([r["code"], r["title"], r["track"], r["level"], r["duration_min"], r["published"], r["url"]])

    # Track pages
    tdir = os.path.join(ROOT, "tracks")
    os.makedirs(tdir, exist_ok=True)
    for f in os.listdir(tdir):
        os.remove(os.path.join(tdir, f))
    groups = collections.OrderedDict()
    for r in rows:
        groups.setdefault(r["prefix"], []).append(r)
    order = sorted(groups, key=lambda p: (p == NO_CODE, names[p].lower()))
    for p in order:
        title = names[p] if p == NO_CODE else f"{names[p]} ({p})"
        with open(os.path.join(tdir, f"{p}.md"), "w") as f:
            f.write(f"# re:Invent 2026 — {title}\n\n[← All tracks](../README.md)\n\n"
                    f"{len(groups[p])} recorded sessions.\n\n{table(groups[p])}\n")

    # README
    today = datetime.date.today().isoformat()
    coded = sum(1 for r in rows if r["code"])
    track_rows = "\n".join(
        f"| [{names[p]}](tracks/{p}.md) | {'—' if p == NO_CODE else p} | {len(groups[p])} |" for p in order)
    levels = collections.Counter(r["level"] or "Not tagged" for r in rows)
    level_line = " · ".join(f"{k}: {v}" for k, v in sorted(levels.items()))
    readme = f"""# AWS re:Invent 2026 session recordings — mapped to YouTube

The AWS Events YouTube channel has published the re:Invent 2026 recordings, but there's no
official playlist, and this year's video titles don't include the session code. This repo maps
each recorded session to its video so you can find talks by code, track or level.

**{len(rows)} recordings** ({coded} with a session code) · last updated {today}

- 🔎 **Search and filter:** [the searchable page](https://zaggin.github.io/reinvent-2026-videos/)
- 📄 **Spreadsheet:** [`sessions.csv`](sessions.csv) (GitHub shows it as a searchable table; or download it into Excel or Sheets)
- 📚 **By track:** the table below

Levels: {level_line}

## Tracks

| Track | Code prefix | Recordings |
|---|---|---|
{track_rows}

## How this is built

Each 2026 upload on the [AWS Events channel](https://www.youtube.com/@AWSEventsChannel) carries
YouTube tags with the event (`#awsreinvent2026`), its session code (e.g. `con408`) and its level
(e.g. `400 – expert`). [`scripts/fetch_videos.py`](scripts/fetch_videos.py) reads the channel's recent
uploads through the YouTube Data API and keeps the videos with that event tag;
[`scripts/build.py`](scripts/build.py) produces the CSV, track pages and search page.
Track names come from the session-code prefix.

A [GitHub Action](.github/workflows/refresh.yml) reruns both scripts daily, so new recordings show
up here within a day of AWS publishing them. To run it yourself (needs a free YouTube Data API key,
no other dependencies):

```bash
export YOUTUBE_API_KEY=...   # or save the key in ~/.config/youtube-api-key
python3 scripts/fetch_videos.py
python3 scripts/build.py
```

## Notes

- Only sessions AWS recorded and published appear here. Workshops, chalk talks and builder
  sessions are usually not recorded.
- Codes, levels and tracks come from the tags AWS put on each video. If a tag is wrong or missing,
  the entry is too. Corrections are welcome as issues or pull requests.
- This is a community index, not an official AWS resource. Videos and session content belong to AWS.
"""
    with open(os.path.join(ROOT, "README.md"), "w") as f:
        f.write(readme)

    # Search page (GitHub Pages serves /docs)
    data = [{k: r[k] for k in ("code", "title", "track", "level", "duration_min", "url")} for r in rows]
    tpl = open(os.path.join(ROOT, "scripts", "index.template.html")).read()
    page = (tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
               .replace("__COUNT__", str(len(rows))).replace("__UPDATED__", html.escape(today)))
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "index.html"), "w") as f:
        f.write(page)
    print(f"Built {len(rows)} sessions across {len(groups)} tracks")


if __name__ == "__main__":
    main()
