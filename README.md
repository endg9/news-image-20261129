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
hero panel; it carries no label, because nothing on the page claims
to be a photograph.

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
  Riyadh (hero), Bern (Swiss arms-export vote), Hong Kong
  (citywide checks after the Tuen Mun fire), Beijing (response to
  Taiwan vote),
  Lusail (Qatar GP), Togliatti (overnight drone strikes), Odesa
  (overnight strike).
- **Grid — six more stories:** Bitcoin near $59,300 with Extreme Fear;
  UK benefits portals still offline after a deliberate attack; Beach
  Boys co-founder Mike Love dies at 85; Kate's "Heal" film premieres on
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
(29 November); the Hong Kong checks announcement (29 November) versus
the fire (28 November); the Mike Love death (Saturday night, first
reported 29 November); the Togliatti overnight wave (night of 28–29
November, versus a separate 28 November report); and the One Nation
count (29 November update to the 28 November Victoria result).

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

Reuters, AP, AFP, BBC, SCMP, Kitco, Oilprice, Glasgow Times,
CoinLab, TradingView, NPR, NBC, VolcanoDiscovery, MENAFN. Full per-story links and first-report dates: SOURCES.md.

## Design concept

The poster is a single-day newspaper front page, not a collage and
not a dashboard. That choice drives every other decision on the page.
A front page has a hierarchy a reader already knows: one story
dominates, one picture-led story catches the eye, one analysis piece
sits beside it, and the rest of the day fills the map and the lower
columns. A reader who has never seen this poster before can still
find the most important story in under a second, because the layout
follows a convention that is more than a century old.

The canvas is 1024 by 1024 pixels. Square was chosen deliberately:
the competition grades one square image, and a square front page
lets the masthead span the full width while the map and the grid
below it stay wide enough to read. A taller page would have given
the map more room but would have wasted vertical space on the
masthead and the footer; a wider page would have squeezed the
headline. At 1024 square, every band gets the height it needs and
nothing more, and the whole page renders sharply on a phone screen
as well as on a desktop.

Everything on the page is drawn with PIL shapes — rectangles, lines,
polygons, ellipses and text. There is not a single news photograph
on the poster, because wire photographs are copyrighted and a
front page built from them would be unusable. The one picture on
the page, the burst and rocket in the hero panel, is drawn from
shapes and carries no label; nothing on the page claims to be a
photograph of the event. The map is drawn from public
Natural Earth land geometry, which carries no photo licence at
all. The poster is therefore safe to publish, reproduce and grade
without any rights clearance.

The page is also deterministic by design. Fixed coordinates, fixed
fonts, fixed input order and no timestamps anywhere mean the same
inputs always produce the same PNG bytes. That matters for two
reasons: the build can be re-run and verified by anyone with the
same inputs, and the graded entry embeds the finished PNG, so the
image the judges see is exactly the image that was verified here.

## Layout, section by section

The page reads top to bottom in nine bands, each with a fixed
vertical range. Fixed ranges are a deliberate constraint: a longer
headline can never push the sections below it out of place, and
text that does not fit its box raises an error instead of
overflowing silently onto the next band. The ranges are masthead
0–60, lead 66–198, hero panel 200–248, OPEC+ feature 254–326,
map title and panel 332–592, pin key strip 598–670, story grid
676–902, DATE CHECK box 908–994, and sources footer 998–1022.
Six pixels of paper show between most bands, which keeps the page
from looking like a single solid block while preserving the
front-page rhythm.

The masthead is a navy band 60 pixels tall with a gold rule
underneath it. Navy carries the authority of a newspaper nameplate
and gold marks the boundary between the nameplate and the news.
The title sits left at 36-point bold; the date and the tagline sit
right, right-aligned by measuring their pixel widths. Right
alignment matters because the date string changes length from day
to day, and measuring it keeps the right edge flush regardless of
what the date says. The tagline, "15 stories from one day — every
one first reported today", states the poster's promise in the same
breath as its title.

The lead block is the Spain snap-election story, and it gets the
largest type on the page after the masthead: a 41-point bold
headline over two lines. The kicker above it is red, which is the
poster's signal for "this is the most important thing here". The
headline is split across two lines in the data itself, not by the
wrapper, because a two-line headline needs a controlled break:
"SPAIN VOTES IN SNAP ELECTION" on the first line and "SANCHEZ
FIGHTS TO SURVIVE" on the second. The subline below it is wrapped
to at most two lines at 13-point, and the cap raises if it ever
needs a third. The lead carries the vote and the final polls, not
the outcome, because the first results land after the build window
closes — a poster that guessed the result would be wrong, while a
poster that reports the vote and the polls is right whatever the
result turns out to be.

The hero panel is a 48-pixel navy ticker with a gold top rule. It
is deliberately short: it reads as a news flash rather than a full
story, which is the right register for three missiles intercepted
in the small hours with no casualties. The drawn burst and the
rocket nose cone sit at the left, the big "SUNDAY MISSILES DOWNED"
headline sits beside them, and the short note — "Three downed, no
casualties; one over Riyadh, two east" — sits to the right in a
lighter tone. The band carries no caption: the burst is plainly a
drawn graphic, and no label on the page claims it is a photograph.
The band is only
48 pixels tall, so the burst, the headline and the note all have
to fit in a narrow strip; the sizes were chosen so that nothing
crowds anything else, and the note sits far enough right that it
cannot collide with the headline.

The OPEC+ feature sits below the hero panel and is the page's
analysis piece. Its title is set in 15-point bold navy, and below
it three stat boxes sit on the left while one quota bar sits on
the right. The three stats — four meetings today, Q1 2027 targets
due, group target 31.01 million barrels per day — give the reader
the numbers that define the meeting before any prose is read.
Each stat box is a white card with a red top rule, a big number,
a label and a one-line note, and all three boxes are the same
size, which makes the row read as a single instrument panel. The
quota bar on the right shows Iraq's fight in one picture: green
fills the assessed share just under 5 million barrels per day and
red fills the extra Iraq wants up to 5.2 million. A reader who
never reads the feature text still understands the dispute from
the bar alone, which is exactly what a good chart should do.

The world map is the visual centre of the page and the reason the
poster is called "THE WORLD IN PICTURES". It is a full-width
equirectangular projection of Natural Earth 110m land geometry,
drawn on a sea-coloured panel 992 pixels wide and 238 tall. The
equirectangular projection was chosen because it is honest about
what it is: longitude maps linearly to x and latitude maps linearly
to y, so a reader can estimate any pin's position without knowing
a projection's name. A fancier projection would look better but
would bend the pin positions and make the map harder to read. The
latitude range runs from 84 degrees north to 58 degrees south,
which keeps the Arctic visible while cutting off the empty
Antarctic tail that would otherwise eat a third of the panel. The
graticule is drawn every 30 degrees, the equator is a dashed line,
and the three ocean labels — Pacific, Atlantic, Indian Ocean — are
set in oblique mono at 10 points, quiet enough not to fight the
pins. The map is painted on a separate layer the size of its box
and then pasted into place, so no polygon can ever spill past the
frame; Antarctica's tail in particular would otherwise streak
past the bottom edge. Rings that cross the antimeridian are split
first, or the map would draw one long line across the whole panel
where Russia's far east wraps around the edge.

Nine numbered red pins mark the stories on the map. Red was chosen
because it is the only colour on the page that reads as "look here"
against both the green land and the pale sea. The pins are numbered
1 to 9 in the same order as the key strip below the map, so a reader
can go from map to story and back without hunting. Three pins are
offset from their true locations with a thin leader line back to a
small red dot on the true point: Madrid, Vienna and Lusail. The
offsets exist because the true points would otherwise sit on top of
each other or on top of a coastline label — Madrid and Vienna are
close together on a map this size, and Lusail's dot would collide
with the Gulf coastline. The leader line is one pixel wide, which
is enough to follow with the eye and thin enough not to look like a
border. Every pin's number is centred in its disc by measuring the
number's pixel width, so "1" and "9" sit exactly in the middle.

The pin key strip below the map turns the nine pins into nine
one-line stories. It is laid out as three columns of three entries:
a red number badge, a bold place name, then the story text. The
first text line starts after the place name, and any overflow
continues on a second full-width line — never a third, because a
third line would push into the next row. The strip is the part of
the page a reader actually reads after the map: the map shows
where things happened, the strip says what happened. Keeping the
strip to two lines per entry is what makes the whole page fit in
1024 pixels without shrinking the map.

The story grid below the strip holds the six stories that do not
have a pin. It is three columns by two rows of wide cards, and each
card is a white box with a coloured region square and tag, a bold
headline of at most two lines, and a detail of at most four lines
(three when the headline takes two). The wide-card layout was chosen
over a six-column layout because the headlines need room: a
headline like "Bitcoin near $59,300 as fear hits extreme" cannot
breathe in a narrow column, and the detail line below it would be
reduced to fragments. The region colours let the grid be read by
colour as well as by headline — Europe is navy, the Middle East is
burnt orange, Asia is teal, markets are green, the Americas are steel
blue — so a reader scanning for one region can find it without reading
every card.
The headline cap and the detail cap both raise when they are
exceeded, which means a too-long headline fails the build instead
of silently squeezing the card below it.

The DATE CHECK box is the poster's conscience and its most unusual
feature. It is a red-framed box near the bottom of the page that
names 25 stories that look like 29 November news but are not, each
with the day it really belongs to. It exists because the
competition's hardest problem is not finding news — it is not
passing off yesterday's news as today's. A reader who sees the
Kunar school toll or the Black Friday sales figure in the box knows
exactly why those stories are not on the front page, and the poster
cannot be accused of sloppiness or of padding the day with old
news. The box is laid out as five columns of five items, each item
kept to 35 characters or fewer so it fits the 196-pixel column at
8 points. The red frame is the same red as the pins and the lead
kicker, which ties the box visually to the rest of the page while
marking it as a warning rather than a story.

The footer is a single centred sources line, wrapped to at most
two lines, naming the outlets the day's stories came from. It is
set in 10-point grey, quiet by design: the footer is a citation,
not a story, and it should be findable without competing with the
news above it. The two-line cap keeps it from ever colliding with
the DATE CHECK frame above it.

## Colour and typography

The palette is a single table of named colours, so any shade on the
poster can be audited in one place. Paper is a warm off-white,
(248, 246, 240), rather than pure white: pure white glares on a
phone screen and makes the page look like a blank document, while
the warm paper reads as newsprint. Navy, (18, 32, 54), carries the
masthead, the headlines and the hero panel; a second navy, (36, 56,
84), is used where a lighter authority is needed, such as the
Europe region colour and the section titles. Gold, (196, 150, 44),
marks boundaries — the rule under the masthead and the top rule of
the hero panel — because gold reads as a rule, not as a highlight. Red, (176, 32, 32), is reserved for
things that demand attention: the lead kicker, the pins, the DATE
CHECK frame, and the hold-out part of the quota bar. Green, (24,
104, 52), marks the assessed, confirmed or market-positive side of
a number, and grey, (98, 98, 98), carries labels and secondary
text that must be readable without competing with the headlines.
The sea is a pale blue-grey, (206, 224, 232), and the land is a
muted green, (158, 182, 158), so the map reads as a map rather
than as a chart: the colours are quiet enough that the red pins
stand out, and distinct enough that a reader can tell sea from
land at a glance. The burst in the hero panel uses two oranges,
(245, 180, 40) and (232, 120, 24), because an explosion drawn in
the poster's reds and navies would disappear into the panel.

Typography is DejaVu throughout: Sans Bold for headlines, kickers,
titles and numbers, Sans for body text and details, and Sans Mono
Oblique for the ocean labels. DejaVu was chosen because it is
installed on the build machine, it renders cleanly at small sizes,
and it covers the poster's character set without missing-glyph
boxes. Every string on the poster uses ASCII-safe punctuation —
straight quotes, plain hyphens, no smart quotes or en dashes — so
nothing on the page can render as a hollow box. Font sizes are
chosen per role, not per whim: the masthead title is 36 points,
the lead headline is 41, the hero headline is 28, section titles
are 15, card headlines are 11 bold, card details are 11 regular,
the DATE CHECK items are 8, and the footer is 10. The hierarchy is
visible in the numbers alone: the biggest type belongs to the
biggest story, and the smallest type belongs to the box that lists
what the page left out.

## Story selection

Fifteen stories made the page, and the selection was driven by
three tests: the story had to be first reported on 29 November
2026, it had to matter to a reader of world news, and it had to
add something the other fourteen did not already cover. The lead
is Spain's snap election because an election in a major European
democracy, with 38.7 million voters and a parliament that could
change hands, is the day's biggest democratic event. The hero is
the Sunday missile interceptions because three ballistic missiles
downed over a capital and an oil province in the small hours is
the day's sharpest security event, and it is also the day's most
visual story. The feature is OPEC+ because a meeting that sets
production targets for the world's largest oil-producing group
shapes energy prices for everyone, and the Iraq quota fight gives
it a human conflict inside the numbers.

The six map pins beyond the big three were chosen for geographic
spread: Bern for a European referendum on neutrality, Hong Kong for
the citywide checks ordered after cigarettes were found at a
scaffold fire, Beijing for China's first formal response to Taiwan's
local elections, Lusail for the Qatar Grand Prix, Togliatti for an
overnight drone wave on a Russian rocket-fuel plant, and Odesa for an
overnight strike on a Ukrainian port city. Together with Madrid, Vienna and Riyadh, the
nine pins cover Europe, the Middle East, Asia and the Gulf in a
single view, and no two pins tell the same kind of story: a vote,
a toll, a statement, a race, two strikes on different sides of
the same war, and three stories that are themselves the lead,
the feature and the hero.

The six grid cards fill the gaps the map cannot: Bitcoin near
$59,300 with the Fear & Greed index at 11 covers markets; the UK
benefits portals still offline covers a cyberattack on a state's
welfare system; Mike Love's death covers music and obituary news;
Kate's "Heal" film covers culture and a royal recovery story; the
M5.0 Okinawa quake covers a natural event; and One Nation topping
20 percent in the Victoria count covers Australian politics. The
grid deliberately mixes hard news, markets, culture and sport so
the page reads as a whole day rather than a single theme. What was
left out is documented in the DATE CHECK box: 25 candidates that
looked like today's news but belonged to earlier days, including
four — the Kunar toll, the JMBF garment toll, the Moe Bye toll and
the Madama killing — that were demoted from kept stories on
re-verification when their figures turned out to have run on
28 November.

## The date rule, in practice

The competition asks for one day's news in one image, and the
hardest part of that brief is the word "one day". News does not
arrive in neat daily bundles: a figure published on Sunday may
describe an event from Saturday, an article dated Sunday may repeat
a number first published on Friday, and an aggregator may stamp
today's date on a wire that is two days old. The poster's rule is
therefore stated in terms of first reporting, not in terms of the
event date and not in terms of any single page's date stamp. A
story is on the page if and only if its original outlet first
published it on 29 November 2026. The original outlet's
publication date is the only date that counts: not a mirror, not
an aggregator, not a newsletter issue date, not a re-report date.

Forecasts count from the day the forecast was published, so the
final Spanish polls — published Monday 23 November, the last day
before the blackout — are carried as the polls of record even
though the vote itself is 29 November. Evening sports results
count by the day they were played and published, so the Qatar
Grand Prix counts as a 29 November story because the race is run
and reported on Sunday, even though pole position was decided in
Saturday qualifying. A broadcast counts by its broadcast day, so
Kate's "Heal" film counts as 29 November because it premieres on
BBC One on Sunday evening, even though it was announced on 21
November. These are not exceptions to the rule; they are the rule
applied to the way each kind of story is actually published.

Five cards on the page are update cards, and they are documented
as such in SOURCES.md rather than hidden. The OPEC+ expectation
was reported on 27 November, but the meeting it describes happens
on 29 November, and the poster frames the meeting, not a new
decision. The Hong Kong checks were announced on Sunday 29
November, while the fire they respond to was Saturday 28 November,
and the poster names the checks, not the fire. The Mike Love death
happened on Saturday night and was first reported on Sunday 29
November, and the poster does not claim the death happened today.
The Togliatti wave is the overnight wave of 28–29 November, first
reported on the morning of 29 November, distinct from a separate
report on 28 November. The One Nation figure is the Sunday count
update of a Saturday election, and the poster says "in Victoria
count", which names the count, not the election. In every case the
wording on the poster names the figure or the count, never the event
day, so a reader who checks the date will find the poster accurate.

The DATE CHECK box is where the rule is enforced in public. Every
candidate that looked like 29 November news was searched live and
its original outlet's date was read from the article page or the
wire timestamp. Four candidates — the Kunar school blast toll, the
JMBF Bangladesh garment toll, the Moe Bye toll and the Madama
killing — were first kept as stories and then demoted on
re-verification, when their figures turned out to have run on
28 November. That demotion is recorded in SOURCES.md rather than
silently corrected, because the correction is itself evidence that
the date rule was applied rather than assumed. The other 21 items
in the box were excluded on first check, each with its true day
named beside it.

## Reproduction

The poster is built in two steps. First, `render.py` paints the
poster from `stories.json` and the Natural Earth 110m land GeoJSON:

```bash
python3 render.py --geojson /path/to/ne_110m_land.geojson --out entry.png
```

Requirements for this step are Python 3 with Pillow and the
GeoJSON file. The GeoJSON is a build-time input only: it is the
land geometry the map is drawn from, and it is never needed at
grade time, because the graded entry embeds the finished PNG.
The default GeoJSON path points at the shared Natural Earth file
used for the 20261126 entry on this machine; any equivalent 110m
land file produces the same map.

Second, `gen-main.mjs` embeds the finished PNG as base64 inside
`main.ts`:

```bash
node gen-main.mjs entry.png
```

Requirements for this step are Node.js. The generated `main.ts`
is the graded entrypoint: when it runs, it writes `entry.png`
into `$MAKEFUN_OUTPUT_DIR`. The entrypoint is a single file that
carries its own image, so grading needs nothing but the file
itself and a Node 22 runtime.

Determinism is part of the build, not an accident of it. Two runs
of `render.py` with the same inputs produce byte-identical PNGs,
which can be verified with `sha256sum` on the two outputs. The
build was verified this way: `render.py` was run twice and the
two PNGs were byte-identical, and `main.ts` was run end to end
with a fresh output directory and produced an `entry.png` whose
sha256 matched the build's PNG exactly. If a re-run ever produces
a different hash, the inputs changed — a story was edited, a
coordinate moved, or the GeoJSON was swapped — and the difference
should be investigated before the new PNG is trusted.

If the GeoJSON file is missing, `render.py` fails at the load
step with a file error, before any drawing happens; there is no
fallback map and no half-drawn poster. If a headline or detail is
too long for its box, the renderer raises instead of overflowing,
which means a bad story edit fails loudly at build time rather
than silently ruining the page at grade time. Both failure modes
are deliberate: a build that cannot fail loudly is a build that
fails quietly at the worst possible moment.

## What changed during the build

One visual defect was found and fixed after the first render. On
visual review of the first PNG, the hero panel's note text
overlapped the hero headline: the note sat too far left for the
length of the headline, and the two strings collided in the
middle of the 48-pixel band. The fix moved the note's x position
right and re-checked the spacing against the longest headline
the band can carry, so the note and the headline now have clear
air between them at every length the data allows. The fix changed
layout only — no story, no wording and no number was touched —
and the corrected PNG was re-rendered and re-verified before the
entry was committed. The lesson is recorded here because it is
the kind of defect a text-only review cannot catch: the data was
right and the code was right, and only looking at the picture
showed the collision.

The build also went through a date-correction pass before the
first render was trusted. Two stories that were initially kept —
the Kunar toll and the JMBF garment toll — were demoted to the
DATE CHECK box on re-verification, and the borderline cards were
re-worded so that each one names its figure or its count rather
than its event day. The re-wording is visible in the final data:
"in Victoria count" names the count, the OPEC+ feature is titled
as a meeting rather than a decision, and the Hong Kong card names
the checks rather than the fire. None of those wordings existed in
the first draft; all of them exist because the date rule was
applied to the wording as well as to the selection.

A second correction round (round 2, after an independent review
said DON'T SUBMIT) demoted two more kept stories on the same
figure-check: the Moe Bye toll, whose "60 dead" figure was in the
AFP wire of 28 November at 16:02 UTC while the 29 November Yonhap
tally says "at least 59", and the Madama killing, which WAFA
reported on 28 November while the 29 November AFP wire is a
re-report. Both were replaced with stories first reported
29 November — the Hong Kong citywide-checks announcement (pin 5)
and the Mike Love obituary (grid 3) — and both demoted stories
were moved into the DATE CHECK box with their true day, 28
November. The same round fixed two layout defects found on visual
review: the lead subline overlapped the bottom of the headline
("SANCHEZ FIGHTS TO SURVIVE"), so the subline moved from y=162 to
y=174, leaving clean air above and below it; and the hero panel's
"ILLUSTRATED PANEL" label was removed entirely, because there is
no illustration on the panel to label. The corrected PNG was
re-rendered and re-verified visually before the entry was
committed.

## Verification checklist

Each kept story passed the same checks before the entry was
committed. The full trail is in SOURCES.md; this list is the
short form.

- Lead, Spain snap election: vote is 29 November; final polls
  are Reuters, 23 November, the last day before the blackout.
- Hero, Sunday missiles downed: first reported 29 November by
  The Insight International; three missiles, no casualties.
- Feature, OPEC+ meets: meeting is 29 November; expectation is
  Reuters, 27 November, documented as an update card.
- Pin 4, Bern: Reuters, 29 November, 06:05 UTC; four proposals,
  arms-export vote is the neutrality test.
- Pin 5, Hong Kong: SCMP, 29 November; citywide checks announced
  Sunday after cigarettes found at the Saturday Tuen Mun fire site.
- Pin 6, Beijing: Reuters, 29 November; first formal response to
  the Saturday Taiwan local elections.
- Pin 7, Lusail: race day 29 November; Russell on pole from
  Saturday qualifying; Antonelli already champion.
- Pin 8, Togliatti: first reported the morning of 29 November;
  overnight wave, distinct from the 28 November report.
- Pin 9, Odesa: h.ua, 29 November, 03:00 UTC; overnight strike
  damages flats, people hurt.
- Grid 1, Bitcoin: CoinLab and TradingView, 29 November; Fear &
  Greed 11, Extreme Fear, third week.
- Grid 2, UK benefits portals: Glasgow Times, 29 November,
  00:11 UTC; offline 48 hours plus after a deliberate attack.
- Grid 3, Mike Love: AP and NPR, 29 November; Beach Boys
  co-founder dies Saturday night aged 85, first reported Sunday.
- Grid 4, Kate's "Heal" film: BBC One premiere 29 November,
  18:40 GMT; announcement was 21 November, broadcast is today.
- Grid 5, Okinawa quake: VolcanoDiscovery, 29 November, 04:19
  UTC; M5.0 off Naha, light shaking, no damage reported.
- Grid 6, One Nation: MENAFN via ABC, 29 November, 07:52 GMT;
  Sunday count update, more than 20 percent with 57 percent
  tallied.
- DATE CHECK: 25 excluded candidates, each with its true day;
  two demoted from kept stories on re-verification.
- Determinism: render.py run twice, byte-identical PNGs;
  main.ts run end to end, output hash matches the build PNG.
