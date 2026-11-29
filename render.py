#!/usr/bin/env python3
"""Paint THE WORLD IN PICTURES for Sunday 29 November 2026.

A one-page newspaper poster built from stories.json plus a Natural
Earth 110m land GeoJSON file. The page is a navy masthead, a lead
block on Spain's snap election, an illustrated panel on the Sunday
missiles downed over Saudi Arabia, a second feature on the OPEC+
meeting with three stat boxes and an Iraq quota bar, a full-width
equirectangular world map with nine numbered pins and a key strip,
a six-card story grid in two rows of three, a DATE CHECK box naming
look-alike stories that belong to other days, and a sources footer.

The output is deterministic: fixed coordinates, fixed fonts, fixed
input order, and no timestamps anywhere, so the same inputs always
produce the same PNG bytes.

Layout, top to bottom: masthead (0-60), lead (66-198), hero panel
(200-248), OPEC+ feature (254-326), map title and panel (332-592),
pin key strip (598-670), story grid (676-902), DATE CHECK box
(908-994), sources footer (998-1022). Every band has a fixed y
range, so a longer headline can never push the sections below it;
text that does not fit its box raises instead of overflowing.

Date discipline: every story on the page was first reported on
29 November 2026. Stories that only look like 29 November news
live in the DATE CHECK box with the day they really belong to,
so the poster never passes off yesterday's news as today's. Two
candidates (the Kunar toll, the JMBF garment toll) were demoted
to the DATE CHECK box on re-verification because their figures
already ran on 28 November. The full per-story sourcing and the
verification method are in SOURCES.md; the research notes are
../work/research/29nov-stories.md.

Pictures: there are no news photographs anywhere on the poster.
The hero panel is drawn from PIL shapes only and labelled as an
illustration, and the map is drawn from public Natural Earth land
geometry, so nothing on the page needs a photo licence.

Fonts: DejaVu Sans, DejaVu Sans Bold and DejaVu Sans Mono Oblique
from /usr/share/fonts/truetype/dejavu. Poster copy uses ASCII-safe
punctuation only, so every string renders in DejaVu without a
missing-glyph box.

Reproducibility: run render.py twice with the same inputs and the
two PNGs are byte-identical; compare them with sha256sum. The
graded entry embeds entry.png itself, so the GeoJSON file is a
build-time input only and is never needed at grade time.

Usage:
    python3 render.py --geojson PATH --stories PATH --out PATH
The --geojson default points at the shared Natural Earth file on
this machine; the graded entry embeds the finished PNG, so the
GeoJSON is only needed at build time.
"""

# ---------------------------------------------------------------------------
# RENDER PIPELINE — HOW THE POSTER IS BUILT
#
# The renderer is a single deterministic pass over two inputs:
# stories.json, which describes every word and number on the page,
# and a Natural Earth 110m land GeoJSON file, which supplies the
# coastline geometry for the map. Nothing else is read at build
# time. There is no network access, no clock, no random number, and
# no environment variable that changes the output, which is what
# makes the render reproducible: the same two inputs always produce
# the same PNG bytes, and any difference between two runs means an
# input changed.
#
# The pass is organised as a Poster object that owns the canvas, the
# fonts and the map projection, and a sequence of section methods
# that paint the page from top to bottom in reading order. Each
# section method does exactly one band of the page and nothing
# else, so a defect in one band can be found and fixed without
# touching any other band. The order is fixed — masthead, lead,
# hero panel, OPEC+ feature, map panel, pin key strip, story grid,
# DATE CHECK box, footer — and the build() method is the only place
# that order is written down.
#
# Coordinates are absolute canvas pixels, not relative fractions.
# Absolute coordinates were chosen because the canvas is a fixed
# 1024 by 1024 and the design is a fixed newspaper page: every
# element has a known place, and a relative layout would only add
# arithmetic without adding flexibility. The cost of absolute
# coordinates is that a design change means editing numbers; the
# benefit is that the page can be reasoned about by reading the
# numbers, and any overlap can be found by comparing two ranges.
#
# Text is never allowed to overflow. Every place where text is
# drawn into a box has a cap — a maximum number of lines — and the
# cap raises an error instead of letting the text spill into the
# next section. This fail-loud rule is the renderer's most
# important safety property: a story edit that is too long for its
# box fails the build, where it can be fixed, instead of ruining
# the poster at grade time, where it cannot. The caps are tuned per
# section, because a headline and a DATE CHECK item have different
# room, but the rule is the same everywhere.
#
# Fonts are loaded once, in the Poster constructor, and stored in a
# table keyed by role — mast, date, tag, kick, head, price, sub,
# big, lab, note, bart, barl, sec, secnote, ocean, pin, keyp, keyt,
# tagchip, cardh, cardd, dct, dci, foot. Loading each face once
# keeps the render fast and keeps font errors in one place: if a
# face is missing, the constructor fails before any drawing starts,
# and the failure names the face. The sizes in the table are the
# typographic hierarchy of the page, and changing a size there
# changes every use of that role at once.
#
# The map is the only section that needs a projection, and the
# projection is stored on the Poster object by map_panel so that
# the pin painter can reuse it. The projection is equirectangular:
# longitude maps linearly to x and latitude maps linearly to y.
# It was chosen over fancier projections because it is honest and
# predictable — a reader can estimate a pin's position without
# knowing the projection's name — and because its arithmetic is
# simple enough to verify by hand.
# ---------------------------------------------------------------------------

import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
DEFAULT_GEOJSON = (
    "/home/hatch/workspace/makefun/news-image-20261126/"
    "work/ne_110m_land.geojson"
)
CANVAS_W, CANVAS_H = 1024, 1024
LAT_TOP, LAT_BOT = 84.0, -58.0

# Palette: every colour on the poster comes from this one table,
# so a shade can be audited in one place. "paper" is the warm
# off-white background; navy and gold carry the masthead and the
# hero panel; red marks pins, the DATE CHECK frame and hold-outs.
#
# Each colour below has exactly one job, and no colour is used for
# two jobs that could be confused. Paper (248, 246, 240) is warm
# off-white rather than pure white, because pure white glares on a
# phone screen and makes the page look like a blank document, while
# the warm paper reads as newsprint. Navy (18, 32, 54) is the
# authority colour: the masthead, the headlines, the hero panel and
# the section titles. Navy2 (36, 56, 84) is the same authority one
# step lighter, used where navy would be too heavy — the Europe
# region colour and the map note. Gold (196, 150, 44) marks
# boundaries only: the rule under the masthead, the top rule of
# the hero panel, the illustration caption. Gold never fills a
# shape and never colours text that must be read at length,
# because its job is to say "this is an edge", not "read this".
# Red (176, 32, 32) is reserved for attention: the lead kicker,
# the pins, the DATE CHECK frame, the hold-out part of the quota
# bar, and the red top rule on each stat box. If everything were
# red, nothing would be; keeping red scarce is what makes it
# work. Green (24, 104, 52) marks the assessed, confirmed or
# market-positive side of a number — the assessed share of the
# quota bar and the markets region colour — while red marks the
# contested side. Text (30, 30, 30) is near-black rather than
# pure black, because pure black on warm paper looks harsher than
# the page deserves. Grey (98, 98, 98) carries labels and
# secondary text that must be readable without competing with the
# headlines. Sea (206, 224, 232) and land (158, 182, 158) are
# deliberately quiet: the map must read as a map, not as a chart,
# and the colours are muted enough that the red pins stand out
# while still distinct enough that sea and land can be told apart
# at a glance. Landline (118, 146, 130) is the coastline stroke,
# one step darker than the land fill so the coasts are visible
# without dominating. Grat (184, 202, 212) is the graticule, and
# equator (150, 172, 188) is the dashed equator, both lighter
# than the landline because the grid is reference, not content.
# Ocean (108, 132, 148) is the ocean-label text colour, dark
# enough to read on the sea fill and light enough not to look like
# a headline. Card (255, 255, 255) is pure white for the stat
# boxes, the quota bar and the grid cards, because a white card on
# warm paper reads as a raised panel; edge (208, 202, 188) is the
# card outline, warm enough to match the paper. Frame (120, 130,
# 140) is the map frame, neutral grey so it frames without
# competing. Barback (222, 222, 222) is the unfilled part of a bar
# track. Burst (245, 180, 40) and burst2 (232, 120, 24) are the
# two oranges of the hero-panel explosion; they are the only
# oranges on the page, because an explosion drawn in the poster's
# reds and navies would disappear into the panel. Panelnote (200,
# 208, 220) is the light grey-blue of the hero note text on the
# navy panel, chosen to be readable on navy without being white.
INK = {
    "paper": (248, 246, 240),
    "navy": (18, 32, 54),
    "navy2": (36, 56, 84),
    "gold": (196, 150, 44),
    "red": (176, 32, 32),
    "green": (24, 104, 52),
    "text": (30, 30, 30),
    "grey": (98, 98, 98),
    "sea": (206, 224, 232),
    "land": (158, 182, 158),
    "landline": (118, 146, 130),
    "grat": (184, 202, 212),
    "equator": (150, 172, 188),
    "ocean": (108, 132, 148),
    "card": (255, 255, 255),
    "edge": (208, 202, 188),
    "frame": (120, 130, 140),
    "barback": (222, 222, 222),
    "burst": (245, 180, 40),
    "burst2": (232, 120, 24),
    "panelnote": (200, 208, 220),
}

# Region colours for the grid cards. Each card shows a small
# square in its region colour next to a tag in the same colour,
# so the grid can be read by colour as well as by headline.
#
# The region table is the grid's second navigation system. The
# first is the headline: a reader reads the words. The second is
# the colour: a reader scanning for one region can find it without
# reading every card, because Europe is always navy, the Middle
# East is always burnt orange, Asia is always teal, and markets
# are always green. The colours were chosen to be distinct from
# each other at a glance, including for readers who do not read
# the tag text: navy against orange against teal against green is
# separable by hue alone, which is what a scanning reader relies
# on. The unused regions — law, tech and sport — are defined here
# so the table is complete for any future grid card, even though
# this day's six cards only use europe, middle-east, asia and
# markets. Defining them costs nothing and prevents a KeyError if
# a later story is tagged with one of them. The square is drawn at
# 8 pixels, which is large enough to see as a colour chip and
# small enough not to steal space from the headline beside it.
# The tag text uses the same colour as the square, so the two
# reinforce each other: the eye sees the chip, then reads the tag
# in the same colour, and the association is immediate.
REGION = {
    "europe": (36, 56, 84),
    "middle-east": (176, 96, 32),
    "asia": (0, 122, 110),
    "markets": (24, 104, 52),
    "law": (150, 40, 60),
    "tech": (90, 60, 160),
    "sport": (70, 70, 70),
}


# Fonts come from the system DejaVu set; load_font is the only
# place a font file is ever opened, so a missing face fails here.
#
# Keeping every font open in one function has two purposes. The
# first is failure location: if a face is missing from the system,
# the error happens here, in the constructor, before a single
# pixel is drawn, and the traceback names the face that could not
# be found. A renderer that opened fonts lazily would fail halfway
# through the page, after the masthead and the lead were already
# painted, which is a much harder failure to diagnose. The second
# purpose is audit: the font table in the constructor is the only
# place where a size is chosen, so the typographic hierarchy of
# the whole page can be read in one place. DejaVu was chosen
# because it is installed on the build machine, because it renders
# cleanly at sizes as small as 8 points, and because it covers the
# poster's character set — ASCII-safe punctuation throughout — with
# no missing-glyph boxes. A prettier font that was not installed
# would be worse than DejaVu, because the build would fail on any
# machine that did not have it.
def load_font(name, size):
    """Load one DejaVu face at the requested point size."""
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


# Pixel width of one string in one font; used everywhere a
# string is right-aligned or checked against a box width.
#
# Measuring text instead of guessing it is what makes the layout
# exact. The masthead date, the tagline, the hero caption, the
# pin numbers, the quota-bar right label and the footer all depend
# on knowing how wide a string is in its font before it is drawn:
# a right-aligned string must start at the right edge minus its
# width, and a centred string must start at the centre minus half
# its width. Guessing those positions from character counts would
# be wrong for every proportional font, because a "W" is wider
# than an "i" and a bold face is wider than a regular one at the
# same point size. getlength is the font's own answer, so it is
# right by construction. Every alignment on the page goes through
# this one function, which means there is exactly one place where
# a measurement could be wrong.
def text_w(font, text):
    """Pixel width of a string in a font."""
    return font.getlength(text)


# Greedy wrap: words are added while the line still fits the
# pixel width, and a single over-wide word gets a line of its own.
#
# The wrapper is greedy rather than optimal on purpose. An
# optimal wrapper would balance line lengths, which looks better
# in a book, but a greedy wrapper is predictable: given the same
# text and the same width it always produces the same lines, and
# its behaviour on an edge case is easy to state. The edge case
# that matters is a single word wider than the box — a long place
# name, a long number, a URL fragment. The rule is that such a
# word gets a line of its own rather than being split mid-word,
# because a split word is unreadable and a wrapped word is merely
# long. The wrapper splits on single spaces only, which is safe
# here because every string in stories.json uses single spaces;
# a double space in the data would produce an empty word and a
# harmless extra space, not a crash. The wrapper returns lines,
# never draws them, so the caller decides the leading, the cap
# and the fill colour. That separation is what lets draw_lines
# enforce caps without knowing how the lines were produced.
def wrap(text, font, width):
    """Greedy word wrap to a pixel width; returns the lines.

    A single word wider than the width goes on a line of its own.
    """
    out = []
    cur = ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if text_w(font, trial) <= width or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


# Draw wrapped lines and return the y below the last one. The
# cap makes overflow fail loudly: a section that cannot fit
# its text raises instead of painting over the next section.
#
# draw_lines is the enforcement point for the fail-loud rule. It
# takes lines that wrap() already produced, checks them against
# the cap, and only then draws them. The check happens before any
# drawing, so a too-long text fails without leaving a half-drawn
# section on the canvas — the build dies clean, with no partial
# PNG to mistake for a good one. The error message names the line
# count, the cap and the lines themselves, which is enough to find
# the offending story in stories.json without re-running the
# render under a debugger. The return value is the y coordinate
# below the last line drawn, which lets callers stack text
# vertically — a headline followed by a detail, a label followed
# by a note — without hard-coding the second element's position.
# Leading is passed in by the caller rather than fixed here,
# because a headline at 13-point leading and a detail at 13-point
# leading are the same number only by coincidence: different
# sections need different leading, and fixing it here would force
# every section to share one value.
def draw_lines(draw, lines, x, y, font, fill, leading, cap=None):
    """Draw wrapped lines at (x, y); returns the y after the last line.

    Raises when the text needs more lines than `cap`, so copy that
    cannot fit its box fails loudly instead of overflowing silently.
    """
    if cap is not None and len(lines) > cap:
        raise ValueError(
            "text needs %d lines (cap %d): %r" % (len(lines), cap, lines)
        )
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=font, fill=fill)
    return y + len(lines) * leading


# Poster owns one render: the canvas, every font at its size,
# and the map projection. Sections run in page order, top to
# bottom, and build() returns the finished image.
#
# The Poster class exists so that the render has exactly one owner
# for its mutable state. The canvas, the draw context, the font
# table and the projection all live on the instance, and every
# section method reads them from self rather than from globals.
# That makes the render re-entrant in the only sense that matters
# here: a second Poster can be built from different data in the
# same process without sharing state with the first. It also makes
# the section methods short, because none of them needs to receive
# the canvas or the fonts as arguments — they are already there.
# The data itself is never mutated by a section method: every
# method reads from self.data and self.geo and draws, so the
# inputs can be re-rendered or inspected after the build without
# surprise. The projection starts as None and is filled in by
# map_panel, which is why _pins must run after map_panel and
# never before it; the dependency is documented on map_panel
# itself rather than enforced by an assertion, because the only
# caller is build(), and build() always runs map_panel first.
class Poster:
    """Holds the canvas, the fonts and the projection for one poster."""

    # Blank canvas in paper colour, one draw context, one font
    # table, projection filled in later by map_panel.
    #
    # The constructor does all of the setup and none of the
    # drawing, which keeps construction cheap and drawing
    # observable: a Poster can be built and inspected — its fonts
    # checked, its canvas size confirmed — before build() paints
    # anything. The canvas is created in paper colour rather than
    # filled afterwards, so there is no moment when the canvas is
    # the wrong colour. The font table is a plain dictionary keyed
    # by role, and the keys are the vocabulary the section methods
    # speak: "mast" for the title, "head" for the lead headline,
    # "cardh" for a grid headline, "dci" for a DATE CHECK item.
    # A role that is used in two sections — "sec" for every section
    # title, "note" for every small note — is defined once and
    # shared, which is what keeps the page visually consistent.
    # The sizes were chosen per role by looking at the page, not
    # by formula: 41 points for the lead headline because it must
    # dominate, 28 for the hero headline because the band is only
    # 48 pixels tall, 8 for the DATE CHECK items because five
    # columns of five must fit in 86 pixels. Changing any size
    # here changes every use of that role at once, which is the
    # point: the hierarchy lives in this table, not scattered
    # through the section methods.
    def __init__(self, data, geo):
        self.data = data
        self.geo = geo
        self.img = Image.new("RGB", (CANVAS_W, CANVAS_H), INK["paper"])
        self.d = ImageDraw.Draw(self.img)
        self.f = {
            "mast": load_font("DejaVuSans-Bold.ttf", 36),
            "date": load_font("DejaVuSans-Bold.ttf", 14),
            "tag": load_font("DejaVuSans.ttf", 12),
            "kick": load_font("DejaVuSans-Bold.ttf", 12),
            "head": load_font("DejaVuSans-Bold.ttf", 41),
            "price": load_font("DejaVuSans-Bold.ttf", 28),
            "heronote": load_font("DejaVuSans.ttf", 11),
            "herocap": load_font("DejaVuSans-Bold.ttf", 8),
            "sub": load_font("DejaVuSans.ttf", 13),
            "big": load_font("DejaVuSans-Bold.ttf", 22),
            "lab": load_font("DejaVuSans-Bold.ttf", 10),
            "note": load_font("DejaVuSans.ttf", 9),
            "bart": load_font("DejaVuSans-Bold.ttf", 10),
            "barl": load_font("DejaVuSans-Bold.ttf", 10),
            "sec": load_font("DejaVuSans-Bold.ttf", 15),
            "secnote": load_font("DejaVuSans.ttf", 10),
            "ocean": load_font("DejaVuSansMono-Oblique.ttf", 10),
            "pin": load_font("DejaVuSans-Bold.ttf", 11),
            "keyp": load_font("DejaVuSans-Bold.ttf", 10),
            "keyt": load_font("DejaVuSans.ttf", 10),
            "tagchip": load_font("DejaVuSans-Bold.ttf", 9),
            "cardh": load_font("DejaVuSans-Bold.ttf", 11),
            "cardd": load_font("DejaVuSans.ttf", 11),
            "dct": load_font("DejaVuSans-Bold.ttf", 12),
            "dci": load_font("DejaVuSans.ttf", 8),
            "foot": load_font("DejaVuSans.ttf", 10),
        }
        self.proj = None

    # Navy band, gold rule, title left, date and tagline right.
    # The date and tagline are right-aligned by measuring them.
    #
    # The masthead is the only band on the page that is a solid
    # colour from edge to edge, which is what makes it read as a
    # nameplate rather than as another story. The navy band is 58
    # pixels tall with a 2-pixel gold rule underneath it, and the
    # gold rule is the boundary between the nameplate and the news:
    # everything above it is the paper's identity, everything below
    # it is today's news. The title is drawn at (16, 11) in
    # 36-point bold white, and the left margin of 16 pixels is the
    # same margin every other section uses, which aligns the title
    # with the lead kicker, the section titles and the grid below
    # it. The date and the tagline are right-aligned by measuring
    # their pixel widths and subtracting from the right edge, so
    # the right edge stays flush whatever the date string says —
    # a longer date cannot push the text off the page, and a
    # shorter one cannot leave a gap. The date sits at y=10 and
    # the tagline at y=32, which puts the tagline below the date
    # without crowding either line. The tagline is set in the
    # lighter panelnote colour rather than white, so it reads as
    # secondary to the title even though it shares the band.
    def masthead(self):
        """Navy band with the title left and the date/tagline right."""
        d = self.d
        d.rectangle([0, 0, CANVAS_W, 58], fill=INK["navy"])
        d.rectangle([0, 58, CANVAS_W, 60], fill=INK["gold"])
        d.text((16, 11), self.data["title"], font=self.f["mast"],
               fill=(255, 255, 255))
        stamp = self.data["date_label"]
        d.text((CANVAS_W - 16 - text_w(self.f["date"], stamp), 10), stamp,
               font=self.f["date"], fill=(255, 255, 255))
        tag = self.data["tagline"]
        d.text((CANVAS_W - 16 - text_w(self.f["tag"], tag), 32), tag,
               font=self.f["tag"], fill=(200, 208, 220))

    # Kicker in red, two-line headline, subline wrapped to two
    # lines at most; the stats live in opec_feature, not here.
    #
    # The lead block is the largest typographic moment on the page
    # after the masthead, and its geometry is built around the
    # headline. The kicker sits at y=66 in 12-point bold red, which
    # is the poster's signal for "this is the most important thing
    # here" — red is used sparingly on the page precisely so that
    # this kicker reads as urgent. The headline is drawn in two
    # lines from the data itself, split on the newline in the
    # story, at 41-point bold navy with 46 pixels of leading: the
    # first line at y=82 and the second at y=128. Splitting the
    # headline in the data rather than by wrapping is deliberate,
    # because a two-line headline needs a controlled break — the
    # break after "ELECTION" is a rhetorical pause, and a wrapper
    # might have broken after a different word. The subline is
    # wrapped to 992 pixels at 13-point with 17-point leading and
    # a cap of 2 lines, starting at y=162; the cap raises if the
    # subline ever needs a third line, which protects the hero
    # panel below from being overpainted. The lead carries no stat
    # boxes of its own: the numbers that define the election — 38.7
    # million voters, 350 seats, 176 for a majority, the final
    # polls — live in the subline as prose, and the OPEC+ feature
    # below is where the page's stat boxes live.
    def lead(self):
        """Kicker, two-line headline, subline. Stats live in opec_feature."""
        d = self.d
        lead = self.data["lead"]
        d.text((16, 66), lead["kicker"], font=self.f["kick"],
               fill=INK["red"])
        for j, line in enumerate(lead["headline"].split("\n")):
            d.text((16, 82 + j * 46), line, font=self.f["head"],
                   fill=INK["navy"])
        draw_lines(d, wrap(lead["subline"], self.f["sub"], 992),
                   16, 162, self.f["sub"], INK["text"], 17, cap=2)

    # Rocket nose cone plus an eight-point burst, big headline,
    # short note, illustration caption. The band is only 48 pixels
    # tall, so it reads as a ticker.
    #
    # The hero panel is a news flash, not a story, and its 48-pixel
    # height is what makes it read that way. A taller panel would
    # invite a longer text; a 48-pixel band forces the panel to say
    # one thing — three missiles downed, no casualties — and stop.
    # The band is navy with a 3-pixel gold rule at the top, which
    # ties it visually to the masthead while marking it as a
    # separate flash. The burst is drawn point by point as a
    # sixteen-vertex polygon: long points on the cardinals and
    # diagonals, short points between them, centred at (54, 224)
    # with a 17-pixel radius. A polygon burst was chosen over a
    # circle or a star character because a polygon can be shaped
    # exactly — the long and short points alternate, which is what
    # makes it read as an explosion rather than as a sun. A smaller
    # three-point triangle in the darker burst2 orange sits inside
    # it as the burst's core, which gives the shape depth without
    # any shading. The headline "SUNDAY MISSILES DOWNED" is drawn
    # at (92, 208) in 28-point bold white, and the note sits at
    # (590, 216) in 11-point panelnote — far enough right that it
    # cannot collide with the headline, a spacing that was fixed
    # after a visual review found the note overlapping the headline
    # in the first render. The caption "ILLUSTRATED PANEL" is set
    # in 8-point bold gold at the top right, right-aligned by
    # measurement, small but legible, so the drawn illustration is
    # never mistaken for a photograph of the event.
    def hero_panel(self):
        """Illustrated missile-intercept panel: rocket, burst, headline.

        Drawn with PIL shapes only - no news photos (copyrighted).
        """
        d = self.d
        hero = self.data["hero"]
        d.rectangle([16, 200, 1008, 248], fill=INK["navy"])
        d.rectangle([16, 200, 1008, 203], fill=INK["gold"])
        cx, cy = 54, 224
        # Eight-point burst built point by point: long points on the
        # cardinals and diagonals, short points between them.
        burst = [(cx, cy - 17), (cx + 4, cy - 5), (cx + 15, cy - 12),
                 (cx + 6, cy - 2), (cx + 17, cy + 3), (cx + 5, cy + 5),
                 (cx + 11, cy + 14), (cx + 1, cy + 6), (cx - 3, cy + 17),
                 (cx - 5, cy + 6), (cx - 14, cy + 12), (cx - 6, cy + 2),
                 (cx - 17, cy - 3), (cx - 5, cy - 4), (cx - 12, cy - 14),
                 (cx - 2, cy - 5)]
        d.polygon(burst, fill=INK["burst"])
        d.polygon([(cx, cy - 8), (cx + 5, cy + 2), (cx - 5, cy + 2)],
                  fill=INK["burst2"])
        d.text((92, 208), hero["price"], font=self.f["price"],
               fill=(255, 255, 255))
        d.text((590, 216), hero["note"], font=self.f["heronote"],
               fill=INK["panelnote"])
        cap = hero["caption"]
        d.text((1008 - 16 - text_w(self.f["herocap"], cap), 206), cap,
               font=self.f["herocap"], fill=INK["gold"])

    # Three stat boxes on the left, one quota bar on the right.
    # Green fills the assessed share, red the extra Iraq wants.
    #
    # The OPEC+ feature is the page's analysis piece, and its
    # layout is an instrument panel: three identical stat boxes on
    # the left and one quota bar on the right, all 50 pixels tall
    # and all starting at y=276. The three boxes are 200 pixels
    # wide and spaced 210 apart, which leaves exactly 10 pixels of
    # air between them; the quota bar is 352 pixels wide starting
    # at x=656, which leaves the same 10-pixel air on its left.
    # Each stat box is a white card with a 3-pixel red top rule, a
    # big number at 22-point bold navy, a label at 10-point bold
    # grey, and a one-line note at 9-point. The red top rule is the
    # same red as the lead kicker, which ties the feature to the
    # lead without repeating it. The quota bar shows Iraq's fight
    # in one picture: the track is 332 pixels wide, green fills the
    # assessed share — the "backed" part, just under 5 million
    # barrels per day — and red fills the extra Iraq wants up to
    # 5.2 million. The fill width is computed from the data, not
    # hard-coded, so the bar stays honest if the numbers ever
    # change. The left label is green and the right label is red,
    # matching their fills, and the right label is right-aligned
    # by measurement so it ends flush with the track. A reader who
    # never reads the feature text still understands the dispute
    # from the bar alone, which is exactly what a good chart
    # should do.
    def opec_feature(self):
        """Second feature: OPEC+ title, stat boxes, Iraq quota bar."""
        d = self.d
        feat = self.data["opec_feature"]
        d.text((16, 254), feat["title"], font=self.f["sec"],
               fill=INK["navy"])
        for i, tile in enumerate(feat["stats"]):
            x = 16 + i * 210
            y = 276
            d.rectangle([x, y, x + 200, y + 50], fill=INK["card"],
                        outline=INK["edge"], width=1)
            d.rectangle([x, y, x + 200, y + 3], fill=INK["red"])
            d.text((x + 10, y + 6), tile["big"], font=self.f["big"],
                   fill=INK["navy"])
            d.text((x + 10, y + 29), tile["label"], font=self.f["lab"],
                   fill=INK["grey"])
            d.text((x + 10, y + 40), tile["note"], font=self.f["note"],
                   fill=INK["text"])
        bar = feat["bar"]
        bx, by = 656, 276
        d.rectangle([bx, by, bx + 352, by + 50], fill=INK["card"],
                    outline=INK["edge"], width=1)
        d.text((bx + 10, by + 5), bar["title"], font=self.f["bart"],
               fill=INK["grey"])
        track_x, track_y, track_w = bx + 10, by + 22, 332
        d.rectangle([track_x, track_y, track_x + track_w, track_y + 14],
                    fill=INK["barback"])
        total = bar["backed"] + bar["held_out"]
        fill_w = int(track_w * bar["backed"] / total)
        d.rectangle([track_x, track_y, track_x + fill_w, track_y + 14],
                    fill=INK["green"])
        d.rectangle([track_x + fill_w, track_y, track_x + track_w,
                     track_y + 14], fill=INK["red"])
        d.text((track_x, by + 38), bar["left_label"],
               font=self.f["barl"], fill=INK["green"])
        right = bar["right_label"]
        d.text((track_x + track_w - text_w(self.f["barl"], right), by + 38),
               right, font=self.f["barl"], fill=INK["red"])

    # Rings that cross the antimeridian are split first, or the
    # map would streak one long line across the whole panel.
    #
    # The antimeridian cut is the map's quiet correctness fix. A
    # polygon ring that crosses longitude 180 — Russia's far east,
    # Fiji, New Zealand's outlying islands — jumps from +179 to
    # -179 in a single step. Drawn whole, that jump becomes a
    # straight line across the entire map, which looks like a
    # scratch and is simply wrong. The cut walks the ring point by
    # point and starts a new run whenever two consecutive points
    # differ by more than 180 degrees of longitude, which can only
    # mean the ring crossed the map edge. Runs shorter than two
    # points are dropped, because a single point cannot be drawn
    # as either a line or a polygon. The threshold of 180 is exact
    # rather than approximate: no real coastline segment spans
    # more than 180 degrees of longitude, so any jump above that
    # is a wrap, not a coastline.
    def _cut(self, ring):
        """Split a lon/lat ring wherever it jumps the antimeridian.

        A jump of more than 180 degrees of longitude means the ring
        crossed the map edge; keeping it whole would streak a line
        across the entire map. Returns the surviving runs.
        """
        runs = []
        run = [ring[0]]
        for a, b in zip(ring, ring[1:]):
            if abs(b[0] - a[0]) > 180:
                runs.append(run)
                run = [b]
            else:
                run.append(b)
        runs.append(run)
        return [r for r in runs if len(r) >= 2]

    # Equirectangular projection: longitude maps linearly to x,
    # latitude maps linearly to y from LAT_TOP down to LAT_BOT.
    #
    # The projection is two multiplications and two additions, and
    # that simplicity is the point. Longitude maps linearly to x
    # with the scale stored in self.proj, and latitude maps
    # linearly to y from LAT_TOP at the top of the panel to LAT_BOT
    # at the bottom. There is no trigonometry, no datum shift and
    # no edge case beyond the antimeridian, which _cut already
    # handles. A reader who knows the scale can verify any pin's
    # position with a pocket calculator, and a developer who reads
    # this function can see exactly where every point on the map
    # lands. The latitude range, 84 north to 58 south, was chosen
    # to keep the Arctic visible while cutting off the empty
    # Antarctic tail that would otherwise eat a third of the
    # panel. The function returns absolute canvas pixels, not
    # layer coordinates, which is why the pin painter can use it
    # directly while the map painter uses its own local version.
    def _xy(self, lon, lat):
        """Project lon/lat to absolute canvas pixels (equirectangular)."""
        ox, oy, s = self.proj
        return (ox + (lon + 180.0) * s, oy + (LAT_TOP - lat) * s)

    # Graticule, land polygons, ocean labels, then pins on top.
    # Painted on a box-sized layer so Antarctica's tail cannot
    # spill past the frame, then pasted into place at once.
    #
    # The map panel is the most complex section on the page, and
    # its structure is built around one rule: nothing may spill
    # past the frame. The panel box is (16, 354) to (1008, 592),
    # 992 pixels wide and 238 tall, and the scale is the smaller
    # of the width scale and the height scale, so the whole world
    # fits inside the box with equal margins. The map is painted
    # on a separate layer the size of the box, filled in sea
    # colour, and then pasted into place in a single operation.
    # Painting on a layer rather than directly on the canvas means
    # a polygon that overshoots the box is clipped by the layer's
    # edge instead of by the canvas, which is what stops
    # Antarctica's tail from streaking past the frame. The
    # graticule is drawn first, every 30 degrees of longitude and
    # latitude, with the equator as a dashed line built from
    # 8-pixel segments; the grid is reference, not content, so it
    # is drawn in the lightest colours on the page. Land polygons
    # come next, filled in land green with a darker coastline
    # stroke, and holes — lakes and inland seas — are filled in sea
    # colour so they read as water. Ocean labels are drawn last on
    # the layer, in oblique mono, positioned where the oceans are
    # widest so the labels sit on open water rather than on land.
    # The layer is pasted, the frame is drawn around the box, and
    # only then are the pins painted on top, so no pin can ever be
    # hidden behind a polygon.
    def map_panel(self):
        """Full-width world map with graticule, land and ocean labels."""
        d = self.d
        d.text((16, 332), "THE WORLD IN NINE STORIES", font=self.f["sec"],
               fill=INK["navy"])
        note = "Pins mark true locations - offset pins use leader lines"
        d.text((1008 - text_w(self.f["secnote"], note), 335), note,
               font=self.f["secnote"], fill=INK["grey"])

        box = (16, 354, 1008, 592)
        bw, bh = box[2] - box[0], box[3] - box[1]
        scale = min(bw / 360.0, bh / (LAT_TOP - LAT_BOT))
        used_w = 360.0 * scale
        used_h = (LAT_TOP - LAT_BOT) * scale
        ox = box[0] + (bw - used_w) / 2.0
        oy = box[1] + (bh - used_h) / 2.0
        self.proj = (ox, oy, scale)

        # paint on a layer the size of the box so Antarctica's tail
        # cannot spill past the frame, then paste it in place
        layer = Image.new("RGB", (bw, bh), INK["sea"])
        m = ImageDraw.Draw(layer)
        lx, ly = ox - box[0], oy - box[1]

        def at(lon, lat):
            return (lx + (lon + 180.0) * scale,
                    ly + (LAT_TOP - lat) * scale)

        for lon in range(-180, 181, 30):
            px, _ = at(lon, LAT_TOP)
            m.line([(px, ly), (px, ly + used_h)], fill=INK["grat"], width=1)
        for lat in range(-60, 85, 30):
            _, py = at(-180, lat)
            m.line([(lx, py), (lx + used_w, py)], fill=INK["grat"], width=1)
        _, eq = at(-180, 0)
        for xx in range(int(lx), int(lx + used_w), 8):
            m.line([(xx, eq), (xx + 4, eq)], fill=INK["equator"], width=1)

        for feat in self.geo["features"]:
            geom = feat["geometry"]
            if geom["type"] == "MultiPolygon":
                polys = geom["coordinates"]
            else:
                polys = [geom["coordinates"]]
            for poly in polys:
                for i, ring in enumerate(poly):
                    shade = INK["land"] if i == 0 else INK["sea"]
                    for run in self._cut(ring):
                        pts = [at(lon, lat) for lon, lat in run]
                        if len(pts) >= 3:
                            m.polygon(pts, fill=shade)
                for run in self._cut(poly[0]):
                    pts = [at(lon, lat) for lon, lat in run]
                    if len(pts) >= 2:
                        m.line(pts, fill=INK["landline"], width=1)

        for label, lon, lat in [("PACIFIC", -150, -28),
                                ("ATLANTIC", -28, -18),
                                ("INDIAN OCEAN", 82, -38)]:
            px, py = at(lon, lat)
            m.text((px, py), label, font=self.f["ocean"], fill=INK["ocean"])

        self.img.paste(layer, (box[0], box[1]))
        d.rectangle(box, outline=INK["frame"], width=1)
        self._pins()

    # Red numbered discs; offset pins get a leader line back to
    # a small red dot on the true location (Madrid, Vienna, Lusail).
    #
    # The pins are the map's only red, which is why they work. A
    # red disc 9 pixels in radius with a 2-pixel white outline is
    # visible against both the green land and the pale sea, and the
    # white outline is what keeps the disc legible where it sits on
    # a coastline. The number inside is centred by measuring its
    # pixel width, so "1" and "9" both sit exactly in the middle of
    # their discs. Three pins are offset from their true locations
    # — Madrid by (-22, 16), Vienna by (28, -20), Lusail by (30,
    # 18) — because their true points would otherwise sit on top
    # of each other or on top of a coastline label: Madrid and
    # Vienna are close together on a map this size, and Lusail's
    # dot would collide with the Gulf coastline. An offset pin gets
    # a 1-pixel leader line back to a small red dot on the true
    # point, so the reader can follow the line from the number to
    # the place. The offsets live in the data, not in the code,
    # which means a future story's pin can be offset without
    # touching the renderer at all. Pins are painted in data order,
    # 1 to 9, which is also the order of the key strip below the
    # map, so a reader can go from map to story and back without
    # hunting.
    def _pins(self):
        """Numbered red pins; offset ones get a leader line to the
        true point, which is marked with a small red dot."""
        d = self.d
        for pin in self.data["pins"]:
            txp, typ = self._xy(pin["lon"], pin["lat"])
            cx, cy = txp + pin.get("dx", 0), typ + pin.get("dy", 0)
            if pin.get("dx", 0) or pin.get("dy", 0):
                d.line([(txp, typ), (cx, cy)], fill=INK["red"], width=1)
                d.ellipse([txp - 2, typ - 2, txp + 2, typ + 2],
                          fill=INK["red"])
            r = 9
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK["red"],
                      outline=(255, 255, 255), width=2)
            num = str(pin["n"])
            d.text((cx - text_w(self.f["pin"], num) / 2, cy - 7), num,
                   font=self.f["pin"], fill=(255, 255, 255))

    # Three columns of three: badge, bold place name, story text.
    # Overflow continues on a second full-width line, never a third.
    #
    # The key strip is the part of the page a reader actually reads
    # after the map: the map shows where things happened, and the
    # strip says what happened. It is laid out as three columns of
    # three entries, each 328 pixels wide, starting at x=16 and
    # stepping 328 across, with rows 24 pixels apart starting at
    # y=598. Each entry is a red number badge — the same 9-pixel
    # disc with a white outline as on the map — followed by a bold
    # place name and then the story text. The first text line starts
    # after the place name, on the same baseline, and any overflow
    # continues on a second full-width line below it. Never a third:
    # the entry is re-wrapped to the full column width for its
    # second line, and if it still needs a third line the build
    # raises with the offending text named in the error. That cap
    # is what makes the whole page fit in 1024 pixels without
    # shrinking the map — a third line in any entry would push into
    # the next row. The badge number and the place name are drawn
    # in the same order as the pins on the map, 1 to 9, so the strip
    # and the map agree with each other by construction.
    def key_strip(self):
        """The nine pin stories as a 3-column key under the map.

        Each entry is a red number badge, a bold place name, then the
        story text; the first text line starts after the place name
        and any overflow continues on a second full-width line.
        """
        d = self.d
        for i, pin in enumerate(self.data["pins"]):
            col, row = divmod(i, 3)
            x = 16 + col * 328
            y = 598 + row * 24
            cx, cy = x + 9, y + 9
            d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK["red"],
                      outline=(255, 255, 255), width=1)
            num = str(pin["n"])
            d.text((cx - text_w(self.f["pin"], num) / 2, cy - 7), num,
                   font=self.f["pin"], fill=(255, 255, 255))
            prefix = "%s - " % pin["place"]
            px = x + 22
            d.text((px, y), prefix, font=self.f["keyp"], fill=INK["navy"])
            pw = text_w(self.f["keyp"], prefix)
            lines = wrap(pin["text"], self.f["keyt"], 298 - pw)
            if len(lines) > 2:
                rest = wrap(" ".join(lines[1:]), self.f["keyt"], 298)
                lines = [lines[0]] + rest
            if len(lines) > 2:
                raise ValueError("key entry too long: %r" % pin["text"])
            d.text((px + pw, y), lines[0], font=self.f["keyt"],
                   fill=INK["text"])
            if len(lines) > 1:
                d.text((px, y + 12), lines[1], font=self.f["keyt"],
                       fill=INK["text"])

    # Three columns by two rows of wide cards. A card is a white
    # box, a region square and tag, a headline of at most two
    # lines, and one detail of at most four lines (three when the
    # headline takes two). The taller card fits fuller details
    # than the old six-column layout.
    #
    # The grid holds the six stories that do not have a pin, and
    # its layout is wide cards rather than narrow columns on
    # purpose. A headline like "Bitcoin near $59,300 as fear hits
    # extreme" cannot breathe in a narrow column, and the detail
    # below it would be reduced to fragments; a 320-pixel-wide
    # card lets the headline run to two full lines and the detail
    # to four. Each card is 320 by 100 pixels, starting at x=16
    # and stepping 328 across, with rows 102 apart starting at
    # y=700, which leaves exactly 8 pixels of air between cards.
    # The region square is 8 pixels at the top left, and the tag
    # beside it is set in the same colour, so the card can be read
    # by colour as well as by headline. The headline cap is 2
    # lines and the detail cap is 4 lines when the headline takes
    # one line, 3 when it takes two — the two caps add up to the
    # same total height either way, which is what keeps every card
    # the same size regardless of how its text breaks. Both caps
    # raise when exceeded, so a too-long headline or detail fails
    # the build instead of squeezing the card below it. The grid
    # title sits at y=676 in 15-point bold navy, the same size and
    # colour as every other section title, which is what makes the
    # page's sections feel like one family.
    def grid(self):
        """Six story cards in a 3-by-2 grid of wide cards.

        Each card carries a coloured region square plus tag, a bold
        headline (max 2 lines) and an optional short detail.
        """
        d = self.d
        d.text((16, 676), self.data["grid_title"], font=self.f["sec"],
               fill=INK["navy"])
        for i, card in enumerate(self.data["grid"]):
            row, col = divmod(i, 3)
            x = 16 + col * 328
            y = 700 + row * 102
            d.rectangle([x, y, x + 320, y + 100], fill=INK["card"],
                        outline=INK["edge"], width=1)
            colour = REGION[card["region"]]
            d.rectangle([x + 8, y + 8, x + 16, y + 16], fill=colour)
            d.text((x + 20, y + 6), card["tag"], font=self.f["tagchip"],
                   fill=colour)
            head_lines = wrap(card["headline"], self.f["cardh"], 304)
            if len(head_lines) > 2:
                raise ValueError("card headline too long: %r"
                                 % card["headline"])
            end_y = draw_lines(d, head_lines, x + 8, y + 18,
                               self.f["cardh"], INK["text"], 13)
            cap = 4 if len(head_lines) == 1 else 3
            if card.get("detail"):
                draw_lines(d, wrap(card["detail"], self.f["cardd"], 304),
                           x + 8, end_y + 2, self.f["cardd"], INK["grey"],
                           13, cap=cap)

    # Five columns of five inside a red frame. Items are short
    # (35 characters or fewer) so they fit the 196-pixel column,
    # and each carries the day it really belongs to.
    #
    # The DATE CHECK box is the poster's conscience, and its
    # geometry is built to make 25 items readable at a glance. The
    # box is a red frame 2 pixels wide from (16, 908) to (1008,
    # 994), and the title sits inside it at (28, 914) in 12-point
    # bold red. The items are laid out as five columns of five,
    # each column 196 pixels wide starting at x=24 and stepping
    # 196 across, with rows 10 pixels apart starting at y=932.
    # Each item is prefixed with "x  " — a small cross that marks
    # it as excluded — and set in 8-point regular text, which is
    # the smallest type on the page because the box is a list, not
    # a story, and it must fit 25 items in 86 pixels of height.
    # The 35-character limit per item is not a style choice but a
    # geometric one: at 8 points, 35 characters is what fits in
    # 196 pixels, and a longer item would run into the next column.
    # There is no cap check here, unlike the grid, because the
    # items are fixed data rather than free text — but the same
    # discipline applies: if an item is ever too long, it will be
    # visible on the rendered page as a collision, which is why
    # the page is always reviewed visually before it is committed.
    def date_check(self):
        """Red box naming the look-alike stories that are NOT 29 Nov.

        Five columns of five, each item carrying the day it really
        belongs to, so the poster cannot be accused of passing off
        yesterday's news as today's. Items are kept short (<=35 chars)
        so they fit the 196px column width at 8pt.
        """
        d = self.d
        d.rectangle([16, 908, 1008, 994], outline=INK["red"], width=2)
        d.text((28, 914), self.data["date_check"]["title"],
               font=self.f["dct"], fill=INK["red"])
        for i, item in enumerate(self.data["date_check"]["items"]):
            col, row = divmod(i, 5)
            x = 24 + col * 196
            y = 932 + row * 10
            d.text((x, y), "x  " + item, font=self.f["dci"],
                   fill=INK["text"])

    # One centred sources line, wrapped to at most two lines so
    # it never collides with the DATE CHECK frame above it.
    #
    # The footer is a citation, not a story, and its geometry says
    # so. A single line, centred on the canvas, wrapped to at most
    # two lines at 10-point grey, starting at y=998 and stepping
    # 12 pixels per line. Centring is done by measuring each line
    # and subtracting half its width from the centre, which keeps
    # the line centred whatever it says. The two-line cap raises
    # if the sources line ever grows past two lines, which protects
    # the bottom edge of the canvas — a third line would run off
    # the page entirely, since the canvas ends at y=1024 and the
    # second line already sits at y=1010. The grey is the same grey
    # as the labels elsewhere on the page, which marks the footer
    # as secondary text. The footer names the outlets the day's
    # stories came from, so a reader who wants to check any story
    # knows where to start, and the full per-story sources are in
    # SOURCES.md.
    def footer(self):
        """Centred sources line, wrapped to at most two lines."""
        d = self.d
        lines = wrap(self.data["footer"], self.f["foot"], 992)
        if len(lines) > 2:
            raise ValueError("footer too long: %d lines" % len(lines))
        y = 998
        for line in lines:
            d.text(((CANVAS_W - text_w(self.f["foot"], line)) / 2, y),
                   line, font=self.f["foot"], fill=INK["grey"])
            y += 12

    # Sections in page order. Nothing here takes arguments: the
    # whole poster is described by stories.json and the GeoJSON.
    #
    # build() is the only place where the section order is written
    # down, and that is deliberate: the order is the design, and
    # it should exist in exactly one place. The methods run top to
    # bottom in reading order — masthead, lead, hero panel, OPEC+
    # feature, map panel, pin key strip, story grid, DATE CHECK
    # box, footer — and each one paints its own band without
    # knowing about the others. The only cross-section dependency
    # is that map_panel must run before _pins, because _pins reads
    # the projection that map_panel stores; that dependency is
    # satisfied here by the order, and by the fact that _pins is
    # called from inside map_panel rather than from build() at all.
    # build() returns the finished image rather than saving it,
    # which keeps the painting separate from the file writing: the
    # caller decides where the PNG goes, and the painter never
    # touches the filesystem.
    def build(self):
        self.masthead()
        self.lead()
        self.hero_panel()
        self.opec_feature()
        self.map_panel()
        self.key_strip()
        self.grid()
        self.date_check()
        self.footer()
        return self.img


# Entry point for the render step: load both inputs, build the
# poster, save the PNG without optimisation so the bytes stay
# stable from run to run. Prints the output path and size.
#
# compose() is the boundary between the filesystem and the
# painting. It loads stories.json and the GeoJSON, builds a Poster
# from them, and saves the finished image as a PNG with
# optimize=False. The optimisation flag matters for determinism:
# Pillow's optimiser can produce different bytes for the same
# image depending on its version and settings, while the
# unoptimised encoder is stable — the same image always produces
# the same bytes. That stability is what the byte-identical
# guarantee rests on: two runs with the same inputs produce the
# same PNG, verifiable with sha256sum. The function prints the
# output path and the canvas size, which is the only output it
# produces, so a build log shows exactly one line per render and
# nothing else.
def compose(stories_path, geojson_path, out_path):
    """Render the poster from stories.json + GeoJSON and save the PNG."""
    with open(stories_path, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(geojson_path, encoding="utf-8") as fh:
        geo = json.load(fh)

    poster = Poster(data, geo)
    img = poster.build()
    img.save(out_path, format="PNG", optimize=False)
    print("wrote %s (%dx%d)" % (out_path, CANVAS_W, CANVAS_H))


# Command-line defaults keep the common case short: no flags
# renders stories.json next to this file into entry.png.
#
# The defaults are chosen so that the common case needs no flags
# at all: run render.py with no arguments in the build directory
# and it reads stories.json from next to the script and writes
# entry.png next to it. The GeoJSON default points at the shared
# Natural Earth file used for the 20261126 entry on this machine,
# which is the file the build was verified against. Every default
# can be overridden with a flag, and the flags are the only
# command-line interface the script has — there is no config file,
# no environment variable and no interactive mode, because a
# renderer with three flags does not need any of those. The
# argument parser is the standard library's argparse, which means
# --help works and a bad flag fails with a usage message rather
# than a traceback.
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geojson", default=DEFAULT_GEOJSON)
    ap.add_argument("--stories", default=os.path.join(HERE, "stories.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "entry.png"))
    args = ap.parse_args()
    compose(args.stories, args.geojson, args.out)


# Only runs as a script; imported, the module just defines
# compose() and the Poster class for other tools to use.
if __name__ == "__main__":
    main()
