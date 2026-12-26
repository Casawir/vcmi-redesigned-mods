"""Portraits of the Huskarl, the Jarl, the Flame gladiator and the Arena champion; the rules are those of portraits.py."""
import math

from PIL import Image, ImageChops, ImageFilter

from . import highlands, portraits
from .engine import luma, noise
from .portraits import MASK, ORIGINAL, Z, behind, halfdiff, polygon, relight, place
from .portraits2 import TWO, area, big, cold_fire, front, lighter, painted, part
from .units import ramp

FAIR = ramp((18, 10, 5), (88, 54, 24), (160, 110, 54), (220, 174, 102), (250, 226, 168))


def repainted(picture, colour):
    """colour(x, y, (r, g, b)) gives the new colour of a pixel or None."""
    out = picture.convert("RGB").copy()
    for y in range(64):
        for x in range(58):
            if c := colour(x, y, out.getpixel((x, y))):
                out.putpixel((x, y), tuple(max(0, min(255, round(v))) for v in c))
    return out


def mountains(scenery):
    """The town's scenery without the specks of its units: it is put together from their portraits."""
    out = scenery.convert("RGB").copy()
    smooth = out.filter(ImageFilter.MedianFilter(5))
    bad = {(x, y) for y in range(64) for x in range(58) if (c := out.getpixel((x, y))) and
           (max(abs(a - b) for a, b in zip(c, smooth.getpixel((x, y)))) > 26 or c[0] > c[2] + 3)}
    bad |= {(x + i, y + j) for x, y in bad for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= x + i < 58 and 0 <= y + j < 64}
    while bad:          # from the edge of a speck inwards
        ready = {p: near for p in bad if len(near := [out.getpixel(q) for i in (-1, 0, 1) for j in (-1, 0, 1)
                                                      if (q := (p[0] + i, p[1] + j)) not in bad and 0 <= q[0] < 58 and 0 <= q[1] < 64]) > 2}
        if not ready:
            break
        for p, near in ready.items():
            grain = 0.93 + 0.14 * noise(p)
            out.putpixel(p, tuple(min(255, round(sum(c[n] for c in near) / len(near) * grain)) for n in range(3)))
        bad -= ready.keys()
    return out


def huskarl(rec, figure, scenery, archive):
    """The helmet of the Swordsman instead of the crest, fair hair, a round shield on the back instead of the axe."""
    red = lambda c: c[0] > 34 and c[0] > c[1] * 1.9 and c[0] > c[2] * 1.9
    hair = lambda x, y, c: red(c) and x < 44 and y < 48 and x + y < 78
    pic = repainted(ORIGINAL[0], lambda x, y, c: FAIR(min(1, (c[0] / 255) ** 0.8 * 0.92 + luma(c) / 700)) if hair(x, y, c) else None)
    body = area([(16, 15), (18, 11), (24, 8), (33, 9), (39, 13), (42, 19), (40, 25), (45, 25), (51, 28), (54, 34), (59, 33), (59, 65), (13, 65),
                 (12.5, 46), (4, 41), (-1, 38), (-1, 22), (8, 20), (12, 26), (15, 23)])
    pic = Image.composite(pic, mountains(scenery), body)
    im, pivot = big(highlands.round_shield())
    im = im.filter(ImageFilter.GaussianBlur(4))
    shield = relight(place(im, TWO, pivot, (45.5, 17.5), 1.0, 14), (26, 66, 140))
    pic = behind(pic, shield, body)
    helm = part(8, [(31.2, 3), (32.8, 3), (33.4, 9), (38, 10.4), (42, 14), (44, 18), (43.6, 20.6), (40, 20), (36, 18.6), (31, 19), (28, 21.6),
                    (25, 21.6), (25.4, 17), (28, 12), (31, 9.4)])
    helm = relight(place(helm, TWO, (34.5, 19), (26.4, 15.2), 1.2, 6, True), (18, 70, 214))
    MASK[0] = lighter(body, shield, helm)
    return front(pic, helm, cast=0.55, rim=0.25)


# ---------------------------------------------------------------------------------------- Jarl
def fur(*outlines, light=lambda x, y: 1.0):
    """Grey-brown fur in the outlines, at Z times the size: light and dark of the Ancient behemoth's back, drawn out
    along the hair, in locks."""
    w, h = TWO[0] * Z, TWO[1] * Z
    coat = painted(99).crop((8, 9, 40, 21)).convert("L")
    coat = coat.resize((coat.width * 5, coat.height * 16), Image.Resampling.BICUBIC)
    mask = polygon(TWO, *outlines)
    out = Image.new("RGBA", (w, h))
    edge, grain = mask.load(), coat.load()
    for y in range(h):
        for x in range(w):
            if edge[x, y]:
                bend = x + 5 * math.sin(y / 17) + 3 * math.sin(x / 11)
                lock = 0.72 + 0.5 * abs(math.sin(bend / 9.5 + noise(int(bend // 30)) * 3)) ** 0.7
                t = grain[round(bend) % coat.width, y % coat.height] / 150 * lock * light(x / Z, y / Z)
                out.putpixel((x, y), tuple(round(v) for v in FUR(max(0, min(1, t * 0.52)))) + (255,))
    return out


FUR = ramp((14, 10, 8), (60, 46, 34), (116, 95, 72), (176, 154, 124), (232, 218, 194))


def hanging(top, locks):
    """An outline with a smooth upper edge and a lower edge in pointed locks. locks: (x, y of the gap, y of the tip)."""
    low = []
    for (x0, gap, tip), (x1, *_) in zip(locks, locks[1:]):
        low += [(x0, gap), (x0 + (x1 - x0) * 0.55, tip)]
    return top + low + [locks[-1][:2]]


def jarl(rec, figure, scenery, archive):
    """The same fur mantle and cloak as in battle; the gold and the fire stay as the town painted them."""
    pic = ORIGINAL[0].convert("RGB")
    him = halfdiff(ORIGINAL[0], scenery, 14).filter(ImageFilter.MedianFilter(3))
    cloth = area([(-1, 36), (17, 36), (12, 44), (6, 56), (5, 65), (-1, 65)], [(46, 38), (59, 42), (59, 62), (45, 58)],
                 [(12, 15), (24, 15), (25, 34), (12, 34)], [(39, 15), (50, 15), (48, 36), (40, 36)])
    blue = Image.new("L", TWO)
    blue.putdata([255 if m > 127 and f and c[2] > c[0] * 1.12 else 0 for c, m, f in zip(pic.getdata(), cloth.getdata(), him.getdata())])
    blue = blue.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.5))
    coat = fur([(0, 0), (58, 0), (58, 64), (0, 64)], light=lambda x, y: 0.62).resize(TWO, Image.Resampling.BOX).convert("RGB")
    pic = Image.composite(coat, pic, blue)
    left = hanging([(24, 17), (17, 14.5), (9, 16.5), (2, 20.5), (-2, 26)],
                   [(-2, 31, 0), (2, 29, 35), (6.5, 29.5, 36), (11, 30, 36.5), (15, 30.5, 38), (19.5, 31, 37), (25, 30, 0)])
    right = hanging([(59, 27), (56, 22), (51, 17.5), (45, 14.5), (39, 17)],
                    [(39, 29, 35), (43, 29.5, 36), (47.5, 30, 36.5), (52, 31, 38), (56, 33, 39), (60, 34, 0)])
    mantle = fur(left, right, light=lambda x, y: 1.25 - 0.028 * max(0, y - 16) - (0.22 if 40 > x > 21 else 0))
    mantle = place(mantle, TWO, (0, 0), (0, 0))
    before = ORIGINAL[0].convert("RGB")
    beard = Image.new("L", TWO)
    beard.putdata([255 if 22 <= n % 58 <= 43 and n // 58 > 12 and max(c) - min(c) < 48 and luma(c) > 92 else 0
                   for n, c in enumerate(before.getdata())])
    head = area([(20, -1), (41, -1), (41, 14), (43, 22), (41, 32), (37, 37), (31, 34), (25, 28), (23, 21), (21, 14)])
    face = area([(21, -1), (41, -1), (40, 16), (41, 25), (36, 36), (29, 32), (24, 24), (23, 14)])
    MASK[0] = figure
    return front(pic, mantle, cast=0.6, rim=0.3, keep=lighter(ImageChops.multiply(beard, head), face))


# ------------------------------------------------------------------------------- the gladiators
def flame_gladiator(rec, figure, scenery, archive):
    """The mountains instead of the blaze behind him; a flame is left at his hand."""
    him = area([(14, 8), (17, 10), (20, 7), (24, 6), (29, 8), (30, 15), (36, 17), (43, 21), (49, 27), (52, 33), (53, 42), (54, 52), (54, 65),
                (-1, 65), (-1, 46), (4, 44), (3, 30), (8, 24), (13, 19), (15, 14)])
    hot = lambda c: c[0] > 120 and c[0] > c[1] * 1.5 and c[0] > c[2] * 1.9
    low = lambda x, y: x < 13 and y > 46

    def cooled(x, y, c):
        if 18 <= x <= 28 and 16 <= y <= 23 and c[0] > c[2] * 1.5:        # its reflection on his face
            l = luma(c)
            return l * 1.2 + 14, l * 0.92 + 10, l * 0.74 + 8
        if hot(c) and not low(x, y):        # the glow of the blaze on his armour
            l = luma(c)
            return l * 0.98, l * 0.56, l * 0.46
        if 17 <= x <= 28 and 13 <= y <= 27:     # his face, in the shadow of the helmet
            return c[0] * 1.3 + 10, c[1] * 1.3 + 6, c[2] * 1.25 + 5
        return None
    pic = Image.composite(repainted(ORIGINAL[0], cooled), mountains(scenery), him)
    MASK[0] = him
    return pic


def arena_champion(rec, figure, scenery, archive):
    """The town's Gladiator in blued steel with the comb on his helmet and the cold fire on his flail."""
    first = archive(GLADIATOR).convert("RGB")
    him = area([(22, 5), (24, 1.5), (34, 1.5), (36, 5), (36, 13), (42, 17), (47, 23), (52, 23), (59, 32), (59, 65), (12, 65), (10, 54), (5, 42),
                (6, 27), (12, 18), (16, 13), (22, 13)])

    def steel(x, y, c):
        l = luma(c)
        if c[0] > c[1] * 2 and c[0] > 60 and x > 46:
            return l * 2.9, l * 2.0, l * 0.75
        if 25 <= x <= 34 and 9 <= y <= 18 and c[0] > c[2] * 1.2 and l > 60:
            return c[0] * 1.1, c[1] * 1.05, c[2]
        return l * 0.86, l * 0.97, l * 1.2
    down = 10
    chest = area([(12, 20), (46, 20), (46, 65), (12, 65)])
    him = ImageChops.multiply(him, lighter(halfdiff(first, scenery, 16).filter(ImageFilter.MaxFilter(3)), chest))
    pic = mountains(scenery)
    pic.paste(repainted(first, steel), (0, down), him)
    mask = Image.new("L", TWO)
    mask.paste(him, (0, down))
    comb, (px, py) = highlands.horsehair("q", 16, 3.1)
    comb = relight(place(comb, TWO, (px / Z, py / Z), (29, 7.6 + down), 0.5, 0, True), (12, 48, 132))
    pic = front(pic, comb, cast=0.5, rim=0.35)
    at = 37, 43 + down
    root = {(x, y) for x in range(58) for y in range(64) if math.dist((x, y), at) < 6.5 and y < at[1] + 1}
    pic, flames = cold_fire(pic, mask, root, 7, fine=2.8, gap=0.05)
    ball = part(86, [(53.4 + 4.2 * math.cos(a / 3), 7.6 + 4.2 * math.sin(a / 3)) for a in range(19)])
    ball = relight(place(ball, TWO, (53.4, 7.6), at, 1.25, 0), (22, 70, 200), (52, 128, 236), 0.85)
    pic = front(pic, ball, cast=0.2, rim=0.3)
    MASK[0] = lighter(mask, comb, flames)
    return pic


GLADIATOR = "sprites/highlands/iconsbig/creatures/cprl158b.png"       # the town's plain Gladiator
portraits.LARGE.update(huskarl=huskarl, jarl=jarl, flameGladiator=flame_gladiator, arenaChampion=arena_champion)
portraits.SMALL.update(huskarl=(0, 0, 54, 54), jarl=(2, 0, 57, 55), flameGladiator=(0, 0, 54, 54), arenaChampion=(0, 0, 54, 54))
