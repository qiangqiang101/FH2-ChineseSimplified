#!/usr/bin/env python3
"""Make FH2's Chinese font (DFYuanMedium-B5.vfont) draw Simplified Chinese.

    python make_chs_font.py <game folder> <NotoSansSC.ttf> <out.vfont> [--weight 500] [--jobs 6]

Every Chinese character is drawn from the TTF. A Traditional character gets its Simplified shape (the entry for U+9AD4
draws U+4F53), so the game's CHT text and mods' zh-Hant text show as Simplified. Everything else (Latin, digits, the
punctuation the game has) is copied from the game's own font.

It has the same characters as the game's font, no more.

Needs: fonttools shapely mapbox_earcut numpy opencc-python-reimplemented

The .vfont format (little endian):
    0x00  the font's name, NUL padded to 0x80
    0x80  u32 glyph count, ... metrics, up to 0xC0
    0xC0  per glyph: u32 code point, f32 advance, u32 vertices, u32 indices, 12 bytes 0     (sorted by code point)
          u32 glyph count again
          per glyph: u32 code point, u32 vertices, u32 indices, vertices x 4 half floats (x, y, u, v), indices x u16
x is 0.5 more than the outline's; a negative x marks the pieces for inward curves, which aren't used here. The game
fills where v - u*u > 0, so with u = 0, v is the distance inside the edge. DFYuanMedium has no kerning table.
"""
import argparse
import struct
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mapbox_earcut
import numpy as np
import opencc
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely.geometry import LineString
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

NAME = "DFYuanMedium-B5.vfont"
# Where OpenCC's one-character answer isn't the commoner reading.
PREFER = {"著": "着", "瞭": "了"}
INSIDE, OUTSIDE = 0.012, 0.045      # the edge strips' width on each side of the outline
SLOPE = 1.343                       # v per unit of distance, as in the game's font
FLAT = 0.0012                       # how far a flattened curve may be from the real one


def is_han(c):
    return 0x3400 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF


def parse(d):
    n = struct.unpack_from("<I", d, 0x80)[0]
    recs = [struct.unpack_from("<IfII", d, 0xC0 + 28 * i) for i in range(n)]
    p = 0xC0 + 28 * n + 4
    out = {}
    for cp, adv, nv, ni in recs:
        if struct.unpack_from("<3I", d, p) != (cp, nv, ni):
            raise ValueError("not laid out as expected (a font with kerning?)")
        end = p + 12 + 8 * nv + 2 * ni
        out[cp] = (adv, nv, ni, d[p + 12:end])
        p = end
    if p != len(d):
        raise ValueError("data left over at the end")
    return out


def build(header, glyphs):
    cps = sorted(glyphs)
    out = bytearray(header[:0xC0])
    struct.pack_into("<I", out, 0x80, len(cps))
    for cp in cps:
        adv, nv, ni, _ = glyphs[cp]
        out += struct.pack("<IfII12x", cp, adv, nv, ni)
    out += struct.pack("<I", len(cps))
    for cp in cps:
        _, nv, ni, data = glyphs[cp]
        out += struct.pack("<3I", cp, nv, ni) + data
    return bytes(out)


class Flatten(BasePen):
    """A glyph's contours as lists of points, in the game font's units."""

    def __init__(self, glyphset, scale):
        super().__init__(glyphset)
        self.k, self.contours = scale, []

    def _moveTo(self, p):
        self.contours.append([p])

    def _lineTo(self, p):
        self.contours[-1].append(p)

    def _qCurveToOne(self, c, e):
        s = self.contours[-1][-1]
        dev = np.hypot(s[0] - 2 * c[0] + e[0], s[1] - 2 * c[1] + e[1]) / 4 * self.k
        n = max(1, int(np.ceil(np.sqrt(dev / FLAT))))
        for i in range(1, n + 1):
            t = i / n
            self.contours[-1].append(tuple((1 - t) ** 2 * s[j] + 2 * t * (1 - t) * c[j] + t * t * e[j] for j in (0, 1)))

    def _curveToOne(self, a, b, e):
        s = self.contours[-1][-1]
        for i in range(1, 9):
            t = i / 8
            self.contours[-1].append(tuple((1 - t) ** 3 * s[j] + 3 * t * (1 - t) ** 2 * a[j] + 3 * t * t * (1 - t) * b[j]
                                           + t ** 3 * e[j] for j in (0, 1)))


def winding(rings, x, y):
    w = 0
    for a in rings:
        b = np.roll(a, -1, 0)
        side = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])
        w += np.sum((a[:, 1] <= y) & (b[:, 1] > y) & (side > 0)) - np.sum((a[:, 1] > y) & (b[:, 1] <= y) & (side < 0))
    return w


def outline(contours, scale, dy):
    """The contours as one shape, filled where the winding number isn't 0, as TrueType does (strokes may overlap)."""
    rings = [np.array(c) * scale + (0, dy) for c in contours if len(c) > 2]
    if not rings:
        return None
    lines = unary_union([LineString(np.vstack([r, r[:1]])) for r in rings])
    faces = []
    for f in polygonize(lines):
        q = f.representative_point()
        if winding(rings, q.x, q.y):
            faces.append(f)
    return unary_union(faces).simplify(0.0004)


def polygons(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-7]


def mesh(shape):
    """-> vertices (x, y, u, v), indices. A solid core just inside the outline, and strips from its edge outwards."""
    V, I = [], []
    for poly in polygons(shape.buffer(-INSIDE, join_style="mitre")):
        poly = orient(poly)                         # outer ring anticlockwise, holes clockwise: inside is on the left
        rings = [np.array(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
        pts = np.concatenate(rings)
        base = len(V)
        V += [(x, y, 0, 1) for x, y in pts]
        t = mapbox_earcut.triangulate_float64(pts, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        for a, b, c in t:
            u, w = pts[b] - pts[a], pts[c] - pts[a]
            I += [base + a, base + b, base + c] if u[0] * w[1] - u[1] * w[0] > 0 else [base + a, base + c, base + b]
        for p in rings:
            e = np.roll(p, -1, 0) - p
            e /= np.maximum(np.hypot(e[:, 0], e[:, 1]), 1e-9)[:, None]
            n = np.stack([e[:, 1], -e[:, 0]], 1)    # each edge's outward normal
            m = n + np.roll(n, 1, 0)
            m /= np.maximum((m * n).sum(1), 0.35)[:, None]
            base, k = len(V), len(p)
            V += [(x, y, 0, INSIDE * SLOPE) for x, y in p]
            V += [(x, y, 0, -OUTSIDE * SLOPE) for x, y in p + m * (INSIDE + OUTSIDE)]
            for i in range(k):
                j = (i + 1) % k
                I += [base + i, base + k + i, base + k + j, base + i, base + k + j, base + j]
    return V, I


def convert(job):
    ch, contours, scale, dy, adv = job
    shape = outline(contours, scale, dy)
    if shape is None:
        return ch, (adv, 0, 0, b"")
    V, I = mesh(shape)
    v = np.array(V, dtype=np.float64)
    v[:, 0] += 0.5
    if v[:, 0].min() <= 0 or len(v) > 0xFFFF:
        raise ValueError(f"U+{ch:04X} can't be stored")
    return ch, (adv, len(v), len(I), v.astype("<f2").tobytes() + np.array(I, "<u2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("ttf")
    ap.add_argument("out")
    ap.add_argument("--weight", type=int, default=500)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()

    original = zipfile.ZipFile(Path(a.game) / "Mount/media/ui/Fonts.zip").read(NAME)
    glyphs = parse(original)
    if build(original, glyphs) != original:
        raise SystemExit("the game's font doesn't come back the same when rewritten")

    font = instantiateVariableFont(TTFont(a.ttf), {"wght": a.weight})
    cmap, gset, upm = font.getBestCmap(), font.getGlyphSet(), font["head"].unitsPerEm
    # As wide as the game's Chinese characters, and level with them: U+56FD's box centred on the game's U+570B's.
    adv = glyphs[0x570B][0]
    old = np.frombuffer(glyphs[0x570B][3], "<f2", glyphs[0x570B][1] * 4).reshape(-1, 4)
    old = old[old[:, 3] > 0][:, 1]
    scale = adv / upm

    def contours(cp):
        pen = Flatten(gset, scale)
        gset[cmap[cp]].draw(pen)
        return pen.contours

    ys = [p[1] * scale for c in contours(0x56FD) for p in c]
    dy = float(old.min() + old.max()) / 2 - (min(ys) + max(ys)) / 2

    cc = opencc.OpenCC("t2s")

    def simplified(cp):
        s = PREFER.get(chr(cp)) or cc.convert(chr(cp))
        return ord(s) if len(s) == 1 and ord(s) in cmap else cp

    want = {c for c in glyphs if is_han(c)}
    shape_of = {c: simplified(c) for c in want}
    missing = [c for c, s in shape_of.items() if s not in cmap]
    jobs = [(s, contours(s), scale, dy, adv) for s in sorted(set(shape_of.values())) if s in cmap]
    with ProcessPoolExecutor(a.jobs) as ex:
        made = dict(ex.map(convert, jobs, chunksize=64))
    for c, s in shape_of.items():
        if s in made:
            glyphs[c] = made[s]
    data = build(original, glyphs)
    parse(data)
    Path(a.out).write_bytes(data)
    print(f"{len(glyphs)} characters, {sum(c != s for c, s in shape_of.items())} drawn as another, "
          f"{len(missing)} not in the TTF, {len(data) / 1e6:.1f} MB, scale {scale:.6f}, dy {dy:.4f}")


if __name__ == "__main__":
    main()
