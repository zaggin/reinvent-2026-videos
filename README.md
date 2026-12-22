# AWS re:Invent 2026 session recordings — mapped to YouTube

Find the re:Invent 2026 session you care about, watch it, and go build it in your own AWS account.

The AWS Events YouTube channel has published the recordings, but there's no official playlist,
and this year's video titles don't include the session code. This repo maps each recorded
session to its video, with a one-line note on what it covers or builds, its session type,
level and speakers.

**934 recordings** (851 with a session code) · last updated 2026-12-22

- 🔎 **Search and filter:** [the searchable page](https://zaggin.github.io/reinvent-2026-videos/) — by keyword, AWS service, topic, track, level or session type
- 🧩 **Recreate it:** sessions list the AWS services they use, with a link to matching sample code in AWS's `aws-samples` and `awslabs` GitHub orgs
- 🛠️ **Want to build along?** Start with the [87 code talks](https://zaggin.github.io/reinvent-2026-videos/?type=Code+talk), where presenters write and run code live
- 📄 **Spreadsheet:** [`sessions.csv`](sessions.csv) (GitHub shows it as a searchable table; or download it into Excel or Sheets)
- 📚 **By track:** the table below

Levels: 100 – Foundational: 94 · 200 – Intermediate: 306 · 300 – Advanced: 431 · 400 – Expert: 89 · 500 – Distinguished: 2 · Not tagged: 12
Types: Breakout session: 531 · Lightning talk: 267 · Code talk: 87 · Mainstage: 32 · Chalk talk: 1

## Tracks

| Track | Code prefix | Recordings |
|---|---|---|
| [AI & Machine Learning](tracks/AIM.md) | AIM | 165 |
| [Amazon Builds on AWS](tracks/AMZ.md) | AMZ | 4 |
| [Analytics](tracks/ANT.md) | ANT | 33 |
| [Application Integration](tracks/API.md) | API | 9 |
| [Architecture](tracks/ARC.md) | ARC | 25 |
| [AWS Perspectives](tracks/AWS.md) | AWS | 16 |
| [Business Applications](tracks/BIZ.md) | BIZ | 41 |
| [Cloud Operations](tracks/COP.md) | COP | 48 |
| [Compute](tracks/CMP.md) | CMP | 19 |
| [Containers](tracks/CON.md) | CON | 22 |
| [Databases](tracks/DAT.md) | DAT | 36 |
| [Developer Community](tracks/COM.md) | COM | 34 |
| [Developer Tools](tracks/DVT.md) | DVT | 36 |
| [Executive Summit](tracks/EXS.md) | EXS | 8 |
| [GHJ](tracks/GHJ.md) | GHJ | 1 |
| [Hybrid Cloud & Multicloud](tracks/HMC.md) | HMC | 23 |
| [Industry Solutions](tracks/IND.md) | IND | 33 |
| [Innovation Talks](tracks/INV.md) | INV | 1 |
| [Leadership (A Leader's Guide)](tracks/SNR.md) | SNR | 16 |
| [Migration & Modernization](tracks/MAM.md) | MAM | 46 |
| [Networking & Content Delivery](tracks/NET.md) | NET | 28 |
| [Open Source](tracks/OPN.md) | OPN | 12 |
| [Partners](tracks/PEX.md) | PEX | 23 |
| [Security, Identity & Compliance](tracks/SEC.md) | SEC | 90 |
| [Serverless](tracks/SVS.md) | SVS | 15 |
| [Startups](tracks/SUP.md) | SUP | 31 |
| [Storage](tracks/STG.md) | STG | 29 |
| [Training & Certification](tracks/TNC.md) | TNC | 5 |
| [WOC](tracks/WOC.md) | WOC | 2 |
| [Keynotes, leadership & other talks (no session code)](tracks/Other.md) | — | 83 |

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

Session type, speakers, topics and AWS services come from the re:Invent 2026 session catalog (AWS Events API, which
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
