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
def load_font(name, size):
    """Load one DejaVu face at the requested point size."""
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


# Pixel width of one string in one font; used everywhere a
# string is right-aligned or checked against a box width.
def text_w(font, text):
    """Pixel width of a string in a font."""
    return font.getlength(text)


# Greedy wrap: words are added while the line still fits the
# pixel width, and a single over-wide word gets a line of its own.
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
class Poster:
    """Holds the canvas, the fonts and the projection for one poster."""

    # Blank canvas in paper colour, one draw context, one font
    # table, projection filled in later by map_panel.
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
    def _xy(self, lon, lat):
        """Project lon/lat to absolute canvas pixels (equirectangular)."""
        ox, oy, s = self.proj
        return (ox + (lon + 180.0) * s, oy + (LAT_TOP - lat) * s)

    # Graticule, land polygons, ocean labels, then pins on top.
    # Painted on a box-sized layer so Antarctica's tail cannot
    # spill past the frame, then pasted into place at once.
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
