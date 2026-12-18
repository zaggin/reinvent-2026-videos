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
    out = ["| Code | Session | Type | Level | Length | Video |", "|---|---|---|---|---|---|"]
    for r in rows:
        about = f"**{md_escape(r['title'])}**"
        if r["summary"]:
            about += f"<br>{md_escape(r['summary'])}"
        out.append(f"| {r['code'] or '—'} | {about} | {r['type'] or '—'} | {r['level'] or '—'} | "
                   f"{r['duration_min']} min | [▶ Watch]({r['url']}) |")
    return "\n".join(out)


def load(name):
    path = os.path.join(ROOT, "data", name)
    return json.load(open(path)) if os.path.exists(path) else {}


def main():
    rows = json.load(open(os.path.join(ROOT, "data", "videos.json")))
    summaries = load("summaries.json")        # one-line notes, written for this repo
    catalog = load("catalog_matches.json")    # type, speakers, topics (from match_catalog.py)
    for r in rows:
        m = re.match(r"[A-Z]+", r["code"])
        r["prefix"] = m.group() if m else NO_CODE
        c = catalog.get(r["video_id"], {})
        r["type"] = c.get("type", "")
        r["speakers"] = c.get("speakers", [])
        r["topics"] = c.get("topics", [])
        r["summary"] = summaries.get(r["video_id"], "")
    names = track_names(rows)
    for r in rows:
        r["track"] = names[r["prefix"]]
    rows.sort(key=lambda r: (r["prefix"] == NO_CODE, r["code"], r["title"]))

    # CSV
    with open(os.path.join(ROOT, "sessions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "title", "summary", "type", "track", "level", "duration_min",
                    "speakers", "topics", "published", "url"])
        for r in rows:
            w.writerow([r["code"], r["title"], r["summary"], r["type"], r["track"], r["level"],
                        r["duration_min"], "; ".join(r["speakers"]), "; ".join(r["topics"]),
                        r["published"], r["url"]])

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
    types = collections.Counter(r["type"] for r in rows if r["type"])
    code_talks = types.get("Code talk", 0)
    readme = f"""# AWS re:Invent 2026 session recordings — mapped to YouTube

Find the re:Invent 2026 session you care about, watch it, and go build it in your own AWS account.

The AWS Events YouTube channel has published the recordings, but there's no official playlist,
and this year's video titles don't include the session code. This repo maps each recorded
session to its video, with a one-line note on what it covers or builds, its session type,
level and speakers.

**{len(rows)} recordings** ({coded} with a session code) · last updated {today}

- 🔎 **Search and filter:** [the searchable page](https://zaggin.github.io/reinvent-2026-videos/) — by keyword, track, level or session type
- 🛠️ **Want to build along?** Start with the [{code_talks} code talks](https://zaggin.github.io/reinvent-2026-videos/?type=Code+talk), where presenters write and run code live
- 📄 **Spreadsheet:** [`sessions.csv`](sessions.csv) (GitHub shows it as a searchable table; or download it into Excel or Sheets)
- 📚 **By track:** the table below

Levels: {level_line}
Types: {" · ".join(f"{k}: {v}" for k, v in types.most_common())}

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

Session type and speakers come from the re:Invent 2026 session catalog (AWS Events API, which
needs a registered attendee's sign-in, so the catalog itself isn't stored here);
[`scripts/match_catalog.py`](scripts/match_catalog.py) matches it to the videos. The one-line notes in
[`data/summaries.json`](data/summaries.json) are written for this repo, not copied from AWS's abstracts.
New videos picked up by the daily refresh appear without a note until one is added.

## Notes

- Only sessions AWS recorded and published appear here. Workshops, chalk talks and builder
  sessions are usually not recorded.
- Codes, levels and tracks come from the tags AWS put on each video. If a tag is wrong or missing,
  the entry is too. Corrections and better notes are welcome as issues or pull requests.
- This is a community index, not an official AWS resource. Videos and session content belong to AWS.
"""
    with open(os.path.join(ROOT, "README.md"), "w") as f:
        f.write(readme)

    # Search page (GitHub Pages serves /docs)
    data = [{k: r[k] for k in ("code", "title", "summary", "type", "track", "level", "duration_min", "url")}
            | {"speakers": ", ".join(r["speakers"])} for r in rows]
    tpl = open(os.path.join(ROOT, "scripts", "index.template.html")).read()
    page = (tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
               .replace("__COUNT__", str(len(rows))).replace("__UPDATED__", html.escape(today)))
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "index.html"), "w") as f:
        f.write(page)
    print(f"Built {len(rows)} sessions across {len(groups)} tracks")


if __name__ == "__main__":
    main()
