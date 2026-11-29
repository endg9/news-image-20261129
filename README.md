# THE WORLD IN PICTURES

**Competition:** news-image-20261129 — "Sum up 29 November's world news in one image"
**Date on the masthead:** Sunday, 29 November 2026
**Stories:** 15 — 1 lead, 1 feature, 1 hero panel, 9 map pins, 6 grid cards
**Pot:** $100, top 50 paid (1st $20, 2nd $12, 3rd $6, 4–10 $2, 11–50 $1.20)
**Entry fee:** $0 (verified via the entry-fee endpoint before building)

## What the poster shows

The page is a one-day newspaper front page, 1024x1024, drawn entirely
with PIL shapes — no news photographs anywhere, because wire photos
are copyrighted. The only illustration is a small drawn burst in the
hero panel, labelled "ILLUSTRATED PANEL".

- **Lead — Spain votes in a snap election.** Polls open 09:00–20:00 CET,
  38.7 million voters, 350 Congress seats, 176 for a majority. Final
  polls (published Monday 23 November, the last day before the blackout):
  PP 31.8%, PSOE 30.9%, Vox 17.3%; all surveys but one put PP+Vox above
  176 seats. Results land after the build window, so the poster carries
  the vote and the polls, not the outcome.
- **Hero panel — Sunday missiles downed over Saudi Arabia.** Three
  ballistic missiles intercepted early Sunday (~02:30 local): one over
  Riyadh, two aimed at the Eastern Province (Al-Ahsa/Abqaiq). No
  casualties. Distinct from Saturday's interceptions.
- **Feature — OPEC+ meets to set 2027 output.** Four meetings today,
  first virtual at 13:00 GMT. Sources told Reuters on 27 November the
  group will keep Q1 2027 targets unchanged (31.01 million bpd). Iraq
  rejects the DeGolyer & MacNaughton capacity estimate (just under 5m
  bpd) and insists it can pump 5.2m bpd; the capacity review is delayed
  to year-end.
- **Map — nine pinned stories:** Madrid (lead), Vienna (OPEC+),
  Riyadh (hero), Bern (Swiss arms-export vote), Moe Bye (Myanmar
  strikes toll reaches 60), Beijing (response to Taiwan vote),
  Lusail (Qatar GP), Togliatti (overnight drone strikes), Odesa
  (overnight strike).
- **Grid — six more stories:** Bitcoin near $59,300 with Extreme Fear;
  UK benefits portals still offline after a deliberate attack; Israeli
  raid kills a man, 57, near Nablus; Kate's "Heal" film premieres on
  BBC; M5.0 quake shakes Okinawa; One Nation tops 20% in the Victoria
  count.
- **DATE CHECK box — 25 look-alike stories that are NOT 29 November
  news**, each with the day it really belongs to. The poster never
  passes off yesterday's news as today's.

## The date rule

Every story on the page was first reported on 29 November 2026 by its
original outlet. A story that only looks like today's news — an article
dated 29 November that repeats a figure first published earlier — goes
in the DATE CHECK box, not on the page. Two candidates were demoted
during research for exactly that reason: the Kunar school blast toll
(10 dead / 110 hurt) and the JMBF Bangladesh garment toll both already
ran on 28 November.

Five cards are borderline "update" cards and are documented as such in
SOURCES.md: the OPEC+ expectation (27 November) versus the meeting
(29 November); the Myanmar toll (29 November tally of strikes from
26–28 November); the West Bank killing (28 November, first reported
29 November); the Togliatti overnight wave (night of 28–29 November,
versus a separate 28 November report); and the One Nation count
(29 November update to the 28 November Victoria result).

## How to build

Requirements: Python 3 with Pillow, Node.js, and the Natural Earth
110m land GeoJSON (build-time input only; the graded entry embeds the
finished PNG, so the GeoJSON is never needed at grade time).

```bash
python3 render.py --geojson /path/to/ne_110m_land.geojson --out entry.png
node gen-main.mjs entry.png
```

`render.py` paints the poster from `stories.json` and the GeoJSON.
`gen-main.mjs` embeds the finished PNG as base64 in `main.ts`.
`main.ts` writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` when it runs.

Determinism: two runs of `render.py` with the same inputs produce
byte-identical PNGs (verify with `sha256sum`).

## Files

- `render.py` — the poster renderer (PIL)
- `stories.json` — all 15 stories, the map pins, the grid, the DATE CHECK list
- `gen-main.mjs` — embeds the PNG into `main.ts`
- `main.ts` — generated; writes `entry.png` at grade time
- `entry.png` — the rendered poster, 1024x1024
- `SOURCES.md` — per-story sourcing, first-report dates, and the verification method
- `README.md` — this file
- `.makefun/freshness.json` — competition anchor (root commit, created by kit init)

## Sources

Reuters, AP, AFP, BBC, Yonhap, Kitco, Oilprice, Glasgow Times,
CoinLab, TradingView, MalaysiaNow, Press TV, NBC, VolcanoDiscovery,
MENAFN. Full per-story links and first-report dates: SOURCES.md.
