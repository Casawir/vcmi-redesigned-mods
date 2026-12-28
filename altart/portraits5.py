"""Portraits of the Asylum and Preserve units; the rules are those of portraits.py."""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import hota, pieces, portraits
from .engine import luma, noise
from .portraits import MASK, ORIGINAL, behind, cut, layered, place, relight
from .portraits2 import TWO, area, big, fan, front, lighter, part
from .portraits3 import repainted
from .portraits4 import horn, start, sunk
from .units import RAMPS, ramp, smooth

CURL = [(16, 4), (22, 1), (30, 0.6), (36, 5), (36.5, 11), (33, 13), (31, 8), (26, 6.6), (21, 9.6), (19.6, 15), (21.6, 20.4), (26.5, 22.6),
        (26.5, 25.8), (20, 25), (15, 19), (14, 10)]      # the horn of the Devil, portrait 56


# ------------------------------------------------------------------------------------- Asylum
def warden(rec, figure, scenery, archive):
    body = [(28, 5), (30, 1), (38, 0), (41, 7), (40, 13), (44, 20), (45, 34), (53, 50), (52, 58), (46, 56), (47, 65), (11, 65), (14, 40), (13, 30), (16, 20), (24, 14)]
    sword = [(18, -1), (26, -1), (26, 10), (18, 12)]
    pic, figure = sunk(rec, 6, add=[body, sword])
    pic.paste(pic.crop((20, 6, 26, 12)), (19, 0))       # the sword on his back goes on upwards
    curl = part(56, CURL, horn=True)
    horns = relight(layered(place(curl, TWO, (34, 10), (37, 12.5), 0.47, -6, True), place(curl, TWO, (34, 10), (32, 12.5), 0.47, 6)), (28, 82, 178), (186, 150, 104), 0.5)
    MASK[0] = lighter(figure, horns)
    return front(pic, horns, cast=0.6, rim=0.45)


def dancer(rec, figure, scenery, archive):
    pic, figure = start(rec)
    hair = part(78, [(8, 14), (12, 11), (18, 9), (24, 10), (26, 14), (22, 17), (20, 22), (19, 30), (18, 38), (12, 46), (7, 56), (2, 58), (2, 44), (5, 30)])
    hair = relight(place(hair, TWO, (24, 13), (36, 6.5), 0.86, 0), (16, 64, 150))
    hair.putdata([(r, g, b, a if g > r * 1.06 or luma((r, g, b)) < 34 else 0) for r, g, b, a in hair.getdata()])
    MASK[0] = lighter(figure, hair)
    return front(pic, hair, cast=0.6, rim=0.3)


def hunter(rec, figure, scenery, archive):
    pic, figure = start(rec)
    hood = part(139, [(28, 3), (33, 5), (35, 10), (36, 18), (36, 28), (32, 33), (30, 27), (32, 21), (31, 12), (27, 10), (24, 14), (24, 22), (26, 28), (30, 33),
                      (24, 36), (12, 30), (18, 25), (20, 14), (23, 6)])
    hood = relight(place(hood, TWO, (27.5, 17), (20.5, 15), 0.94, 0, True), (18, 58, 128), (24, 108, 112), 0.9)
    MASK[0] = lighter(figure, hood)
    return front(pic, hood, cast=0.6, rim=0.3)


HORNS = ((27, 20), (18, 17), (11, 10), (17, 1)), ((42, 19), (51, 16), (57, 9), (51, 1))     # curves from the root to the tip


def crusader(rec, figure, scenery, archive):
    pic, figure = start(rec, own=[[(26, 13), (40, 13), (38, 20), (32, 23), (28, 19)]])
    before = ORIGINAL[0].convert("RGB")
    blade = area([(20, 44), (32, 40), (34, 34), (40, 34), (42, 40), (49, 43), (49, 48), (45, 52), (48, 65), (29, 65), (31, 52), (20, 49)])
    pic = repainted(pic, lambda x, y, c: RAMPS["sun"](max(0, min(1, (luma(o) - 40) / 225)))
                    if blade.getpixel((x, y)) > 127 and (o := before.getpixel((x, y)))[2] > o[0] * 1.08 and luma(o) > 28 else None)
    plume = part(13, [(11, 5), (14, 3.6), (18, 4.4), (20, 7), (19, 9.6), (17, 11), (16, 16), (16.4, 22), (14, 27), (11, 25), (10, 17), (10, 9)])
    crest = relight(place(plume, TWO, (18, 7), (34, 3), 1.25, 8), (20, 44, 92), (160, 34, 36), 0.85)
    helmet = area([(25, -1), (26, 3), (30, 6), (31, 4), (38, 4), (40, 6), (42, -1), (43, 6), (41, 12), (39, 20), (46, 22), (46, 40), (28, 30), (29, 18), (28, 10), (24, 5)])
    MASK[0] = lighter(figure, crest)
    return behind(pic, crest, helmet)


def mare(rec, figure, scenery, archive):
    """Her own painted mane, in the colours of fire. It is drawn again behind itself, larger and darker, so the flames
    are strands of the mane; on black the brighter colour wins, as light does."""
    before = ORIGINAL[0].convert("RGB")
    violet = lambda c: c[2] > c[1] * 1.22 and c[0] > c[1] * 1.12 and max(c) > 40
    pic, figure = start(rec, own=[[(-1, -1), (59, -1), (59, 65), (-1, 65)]])
    hair = {(x, y) for x in range(58) for y in range(64) if violet(before.getpixel((x, y))) and not (32 < x < 47 and 24 < y < 38) and (y > 5 or x > 30) and (x + y > 24)}
    tones = sorted(luma(before.getpixel(p)) for p in hair)
    low, high = tones[len(tones) // 20], tones[-len(tones) // 20]
    burnt = Image.new("RGB", TWO)
    for p in hair:
        burnt.putpixel(p, RAMPS["ember"](max(0.0, min(1.0, (luma(before.getpixel(p)) - low) / (high - low)))))
    soft = Image.new("L", TWO)
    for p in hair:
        soft.putpixel(p, 255)
    soft = soft.filter(ImageFilter.GaussianBlur(0.5))
    pic = Image.composite(burnt, pic, soft)
    mane = Image.composite(burnt, Image.new("RGB", TWO), area([(-1, 20), (20, -1), (59, -1), (59, 24), (47, 20), (36, 10), (24, 18), (12, 40), (-1, 52)]))
    body = ImageChops.subtract(figure, soft)
    whole = Image.new("L", (58 * 8, 64 * 8), 255)
    for size, dim in ((1.13, 0.85), (1.27, 0.6)):
        back = place(cut(mane, whole), TWO, (32, 34), (32, 34), size, -4 * (size - 1) * 10).convert("RGB")
        back = Image.eval(back, lambda v: round(v * dim))
        pic = Image.composite(pic, ImageChops.lighter(pic, back), body)
        figure = lighter(figure, back.convert("L").point(lambda v: 255 if v > 58 else 0))
    warm = soft.filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, round(v * 1.5)))
    glow = ImageChops.add(pic, ImageChops.multiply(pic, Image.new("RGB", TWO, (235, 96, 20))))
    pic = Image.composite(glow, pic, ImageChops.multiply(warm, body))
    MASK[0] = figure
    return pic


def walker(rec, figure, scenery, archive):
    pic, figure = start(rec, add=[[(-1, 10), (20, 0), (59, 0), (59, 65), (-1, 65)]])
    before = ORIGINAL[0].convert("RGB")
    centre = area([(18, 4), (42, 4), (44, 24), (58, 28), (58, 46), (46, 46), (44, 64), (12, 64), (14, 22)])
    pic = repainted(pic, lambda x, y, c: RAMPS["cold"](min(1, luma(before.getpixel((x, y))) / 235))
                    if centre.getpixel((x, y)) < 128 and (o := before.getpixel((x, y)))[0] > 120 and o[2] > 100 else None)
    stars = [p for p in ((8, 12), (52, 15), (45, 22), (4, 42), (50, 52)) if centre.getpixel(p) < 128]
    rays = Image.new("RGBA", TWO)
    for n, (x, y) in enumerate(stars):
        x, y = max(((x + i, y + j) for i in range(-3, 4) for j in range(-3, 4) if 0 <= x + i < 58 and 0 <= y + j < 64), key=lambda p: luma(before.getpixel(p)))
        long = (5, 4)[n % 2]
        for d in range(1, long):
            t = 1 - d / long
            for p in ((x + d, y), (x - d, y), (x, y + d), (x, y - d)):
                if 0 <= p[0] < 58 and 0 <= p[1] < 64:
                    rays.putpixel(p, (*(round(v) for v in RAMPS["cold"](0.4 + 0.6 * t)), round(235 * t ** 0.7)))
    out = pic.convert("RGBA")
    out.alpha_composite(rays)
    MASK[0] = figure
    return out.convert("RGB")


# ----------------------------------------------------------------------------------- Preserve
def wolf(rec, figure, scenery, archive):
    pic, figure = start(rec)
    first = ORIGINAL[0].convert("RGB")
    other = cut(first, ImageChops.multiply(figure, area([(0, 0), (46, 0), (50, 40), (58, 64), (0, 64)])))
    grey = relight(place(other, TWO, (28, 32), (45, 24), 0.86, 0), (18, 62, 158), (118, 124, 134), 0.85)
    MASK[0] = lighter(figure, grey)
    return behind(pic, grey, figure, contact=0.6)


def waspwort(rec, figure, scenery, archive):
    pic, figure = start(rec, own=[[(-1, -1), (59, -1), (59, 65), (-1, 65)]])
    pink = lambda c: c[0] > c[1] * 1.18 and c[0] > 38
    pic = repainted(pic, lambda x, y, c: [luma(c) * k for k in (0.72, 1.0, 1.42)] if figure.getpixel((x, y)) and pink(c) else None)
    small = place(cut(pic, figure), TWO, (31, 40), (31, 42), 0.84)      # room for the thorns under its petals
    pic, figure = scenery.convert("RGB").copy(), small.getchannel("A")
    pic.paste(small.convert("RGB"), (0, 0), figure)
    thorns = []
    for n, a in enumerate((-158, -128, -98, 98, 128, 158)):          # below the flower, where its stalk is
        r = math.radians(a)
        side = a > 0
        thorns.append(horn((31 + 15 * math.sin(r), 32 - 15 * math.cos(r)), (0.95, 0.82)[n % 2], a + (-90 if side else 90), side))
    thorns = relight(layered(*thorns), (44, 124, 230), (206, 188, 158), 0.4)
    MASK[0] = lighter(figure, thorns)
    return behind(pic, thorns, figure)


def mantis(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    pic, figure = start(rec, drop=[[(-1, 24), (22, 27), (24, 44), (8, 44), (-1, 50)], [(36, 12), (59, 12), (59, 46), (46, 44), (40, 30), (34, 22)]])
    pic = repainted(pic, lambda x, y, c: None if (o := first.getpixel((x, y)))[0] > o[2] * 1.5 and o[1] > o[2] * 1.4 or luma(o) > 170 else o)
    wing = part(106, [(0, 1), (3, 1.6), (12, 5), (22, 11), (28, 17), (32, 21.6), (27, 21.6), (20, 19.6), (8, 14.6), (0, 11)])
    wings = [relight(place(wing, TWO, (31, 21), at, size, angle, True), tone, (196, 44, 54), 0.75) for at, size, angle, tone in
             (((37, 29), 1.0, -32, (24, 62, 140)), ((39, 34), 1.05, 0, (34, 92, 200)))]
    wings = layered(*wings)
    MASK[0] = lighter(figure, wings)
    return behind(pic, wings, figure)


def archer(rec, figure, scenery, archive):
    pic, figure = start(rec, paint=[[(-1, 48), (18, 46), (26, 46), (36, 50), (44, 36), (58, 34), (58, 65), (-1, 65)]])
    items = []
    for (x0, x1), a in (((34, 58), -78), ((56, 84), 80), ((8, 34), -42), ((56, 84), 42), ((34, 58), 0)):
        im, pivot = big(pieces.tinted(pieces.fronds(x0, x1), (62, 104, 40), 0.6))
        r = math.radians(a)
        items.append(((im, (pivot[0], 28)), (38 + 9 * math.sin(r), 22 - 7 * math.cos(r)), 0.56, a))
    leaves = fan(items, TWO, (22, 66, 160))
    lady = area([(20, 65), (20, 48), (28, 34), (29, 24), (27, 12), (31, 5), (38, 3), (46, 5), (50, 8), (50, 20), (46, 28), (46, 38), (58, 42), (58, 65)])
    MASK[0] = lighter(figure, leaves)
    return behind(pic, leaves, lady, rim=0.2)


def dragon(rec, figure, scenery, archive):
    pic, figure = start(rec)
    # in battle his body is dark; on the small picture of the head the same colours would hide the eye and the jaws
    lit = pic.convert("RGB").point([min(255, round(255 * (n / 255) ** 0.72 * 1.06)) for n in range(256)] * 3)
    green = Image.new("L", pic.size)
    green.putdata([255 if g > 1.12 * r and g > b else 0 for r, g, b in pic.convert("RGB").getdata()])
    pic.paste(lit, (0, 0), ImageChops.multiply(green, figure.convert("L")))
    im, pivot = big(hota.crystals((70, 224, 150)))
    crystals = [relight(place(im, TWO, pivot, at, size, angle), (12, 84, 226)) for at, size, angle in
                (((42, 35), 0.62, 14), ((26, 17), 0.8, 8))]
    crystals = layered(*crystals)
    head = area([(4, 24), (10, 18), (18, 17), (28, 14), (40, 2), (40, 8), (32, 18), (38, 19), (30, 26), (30, 36), (34, 44), (58, 40), (58, 65), (10, 65), (12, 38), (4, 33)])
    MASK[0] = lighter(figure, crystals)
    return behind(pic, crystals, head)


LARGE = {"nightWarden": warden, "venomDancer": dancer, "rendingHunter": hunter, "oathCrusader": crusader,
         "dreadMare": mare, "starWalker": walker, "packWolf": wolf,
         "thornWaspwort": waspwort, "hunterMantis": mantis, "groveArcher": archer, "emeraldDragon": dragon}
SMALL = {name: (2, 0, 58, 56) for name in LARGE}
portraits.LARGE.update(LARGE)
portraits.SMALL.update(SMALL)
