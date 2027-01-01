"""Portraits of the Fairy units; the rules are those of portraits.py."""
from PIL import Image, ImageChops, ImageFilter

from . import fairy, portraits
from .engine import luma, noise
from .hota import quill
from .portraits import MASK, ORIGINAL, SCENERY, behind, layered, place, relight
from .portraits2 import TWO, area, big, fan, front, lighter, part
from .portraits4 import beside

FINE = 4        # an element that is made here is made this many times larger


class Sheet:
    """What the functions of fairy.py draw on, FINE times the size of the portrait."""

    def __init__(self):
        self.image = Image.new("RGBA", (TWO[0] * FINE, TWO[1] * FINE))

    def put(self, x, y, colour):
        if 0 <= x < self.image.width and 0 <= y < self.image.height:
            self.image.putpixel((x, y), (*(round(max(0, min(255, v))) for v in colour), 255))

    def done(self):
        return self.image.convert("RGBa").resize(TWO, Image.Resampling.BOX).convert("RGBA")


def moved(picture, mask, dx=0, dy=0):
    """The unit moved to the right and down. The rows that come free at the top mirror the scenery beside it."""
    first = ORIGINAL[0].convert("RGB")
    out, figure = Image.new("RGB", TWO), Image.new("L", TWO)
    figure.paste(mask, (dx, dy))
    if dx:
        out.paste(beside(first, mask.filter(ImageFilter.MaxFilter(3)), 64))
        out.paste(SCENERY[0].convert("RGB").crop((0, 0, 15, 64)), (0, 0))       # further right the units of the town always cover it
        out.paste(picture, (dx, dy), mask)
        return out, figure
    bare = beside(first, mask.filter(ImageFilter.MaxFilter(3)), dy + 2)
    for y in range(dy):
        out.paste(bare.crop((0, dy - y, 58, dy - y + 1)), (0, y))
    out.paste(picture, (0, dy))
    return out, figure


def mask_of(picture, rule):
    out = Image.new("L", TWO)
    out.putdata([255 if rule(c) else 0 for c in picture.getdata()])
    return out


def toned(picture, mask, tones, rule=lambda c: True):
    """Repaints the masked part by its own light and dark; the edge of the mask is soft."""
    done = picture.convert("RGB").copy()
    done.putdata([tuple(round(v) for v in tones(min(1.0, luma(c) / 255))) if rule(c) else c for c in done.getdata()])
    return Image.composite(done, picture.convert("RGB"), mask)


# ------------------------------------------------------------------------------------ Night fairy
FAE = [(1, 10), (4, 9), (3, 0), (24, 0), (29, 10), (35, 22), (45, 27), (58, 40), (58, 64), (28, 64), (23, 54), (22, 46), (12, 42), (10, 30), (4, 27), (4, 21), (1, 17)]


FAE_SKIN = [(0, 16), (6, 15), (14, 20), (20, 23), (27, 31), (22, 36), (20, 43), (10, 42), (3, 27)], [(28, 50), (32, 51), (38, 57), (54, 55), (56, 59), (34, 63)]


def fae(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    skin = ImageChops.multiply(area(*FAE_SKIN), mask_of(first, lambda c: not (c[1] >= c[0] * 0.94 and c[1] > c[2] * 1.2) and not (c[0] > c[2] * 3 and c[1] > c[2] * 2)))
    pic, figure = moved(Image.composite(first, rec.convert("RGB"), skin), area(FAE), 9, 4)
    feathers = fan([(big(quill((150, 148, 176), 0.5, 1.0)), (14.5, 17), 0.2, lean) for lean in (-12, -46)], TWO, (30, 104, 206))
    MASK[0] = lighter(figure, feathers)
    return front(pic, feathers, cast=0.35, rim=0.3)


# ----------------------------------------------------------------------------------------- Redcap
HAT = [(19.4, 3), (38.6, 3), (38.4, 16), (40.6, 17), (40.4, 20), (36, 21), (28, 20.4), (20, 21), (16, 20.4), (15.6, 17), (20, 16)]
REDCAP = [(20, 18), (39, 18), (37, 27), (41, 32), (39, 28), (44, 27), (50, 30), (50, 36), (45, 39), (42, 45), (40, 52), (41, 64), (12, 64), (12, 57), (5, 53), (4, 46), (8, 36), (17, 32), (17, 24)]


def redcap(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    hat, body = area(HAT), area(REDCAP)
    bare = first.copy()
    for y in range(22):                 # the scenery where the crown of the old hat was
        for x in range(14, 42):
            bare.putpixel((x, y), first.getpixel((2 * 14 - x if x < 28 else min(57, 2 * 42 - x), y)))
    pic = Image.composite(bare, first, hat.filter(ImageFilter.MaxFilter(3)))
    pic = Image.composite(rec.convert("RGB"), pic, ImageChops.subtract(body, hat))
    pic, body = moved(pic, body, 0, 9)
    cloth = [[luma(first.getpixel((x, y))) / 62 for x in range(21, 37)] for y in range(4, 16)]
    sheet = Sheet()
    f = FINE
    at = (28.6 * f, 26 * f)
    shape = fairy.grown([(0, 4), (8, -52), (-14, -96), (-64, -84), (-76, -24), (-68, 56)], lambda t: (9.2 * (1 - t) ** 1.1 + 2.2) * f, at, 0)
    torn = fairy.grown([(-70, 22), (-90, 40), (-92, 70)], lambda t: (2.4 * (1 - t) + 0.8) * f, at, 0)
    torn = {p: (0.7 + 0.3 * t, across) for p, (t, across) in torn.items()}
    torn.update(shape)
    for (x, y), (t, across) in torn.items():
        if y > 27 * f and t < 0.4:      # the crown ends at the band
            continue
        i, j = (across + 1) * 7.49, 11 * (1 - min(t, 1))
        own = cloth[int(j)][int(i)]
        v = 0.68 - 0.46 * abs(across - 0.25) ** 1.5 - 0.24 * (0.27 < t < 0.35 and across < 0.45) - 0.2 * (0.5 < t < 0.56) - 0.16 * (0.74 < t < 0.79)
        v = v * (0.5 + 0.5 * min(1.6, own)) + 0.1 * (noise(x // 3, y // 3, "felt") - 0.5)
        v -= 0.18 * (t > 0.72 and noise(x // 7, y // 7, "blood") < 0.45)
        sheet.put(x, y, fairy.FELT(max(0.03, min(0.95, v))))
    for (x, y), (t, across) in fairy.grown([(-11 * f, -1 * f), (0, 1.6 * f), (11.4 * f, -1 * f)], lambda t: 2.0 * f, (28.4 * f, 27.6 * f), 0).items():
        if across < -0.3 or noise(x // 5, 7, "edge") > 0.3 or y < 28.6 * f:     # an uneven lower edge
            v = 0.34 - 0.24 * across - 0.2 * max(0, t - 0.6) + 0.22 * (noise(x // 3, y // 3, "rim") - 0.5)
            sheet.put(x, y, fairy.FELT(max(0.03, min(0.95, v))))
    for cx, cy, size in ((35.5, 30.5, 0.8), (35.5, 32.4, 1.1), (5.6, 46, 1.0), (10.4, 43, 0.9)):      # drops
        for x in range(int((cx - size) * f), int((cx + size) * f) + 1):
            for y in range(int((cy - 1.4 * size) * f), int((cy + size) * f) + 1):
                if (x / f - cx) ** 2 + ((y / f - cy) / (1.4 if y / f < cy else 1)) ** 2 <= size ** 2:
                    sheet.put(x, y, fairy.FELT(0.62 if x / f > cx and y / f < cy else 0.42))
    cap = sheet.done()
    MASK[0] = lighter(body, cap)
    return front(pic, cap, cast=0.55, rim=0.45)


# -------------------------------------------------------------------------------------- Dusk stag
STAG = [(0, 40), (10, 39), (18, 33), (24, 25), (19, 18), (19, 12), (26, 15), (30, 16), (38, 15), (47, 15), (46, 21), (43, 23), (50, 30), (50, 37), (37, 37), (35, 46), (26, 64), (0, 64)]
ANTLERS = [(4, 0), (22, 0), (24, 10), (32, 10), (36, 4), (33, 0), (54, 0), (51, 9), (41, 16), (36, 17), (33, 19), (26, 17), (22, 14), (10, 8)]


def stag(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    body, antlers = area(STAG), area(ANTLERS)
    bone = Image.new("L", TWO)
    bone.putdata([255 if c[0] > c[2] * 1.5 and c[0] > c[1] * 1.12 or max(c) < 90 or c[0] > 200 and c[0] > c[2] * 1.2 and c[0] > c[1] * 1.04 else 0 for c in first.getdata()])
    antlers = ImageChops.multiply(antlers, bone)
    pic = toned(first, antlers, lambda t: fairy.HORN(min(1.0, t * 1.1)))
    pic = toned(pic, body, lambda t: fairy.DUSK(min(1.0, t * 1.02)))
    sheet = Sheet()
    f = FINE
    fairy.mane(sheet, 22 * f, 25 * f, 8 * f, 39 * f, 33 * f, 37 * f, 27 * f, 57 * f, 1.4 * f, 12, 9)
    fur = relight(sheet.done(), (8, 33, 92))
    MASK[0] = lighter(body, antlers, fur)
    return front(pic, fur, cast=0.5, rim=0.25)


# ------------------------------------------------------------------------------------ Storm sylph
SYLPH = [(22, 6), (28, 2), (37, 2), (41.4, 8), (41.6, 18), (39, 29), (42.6, 34), (44, 50), (46, 64), (5, 64), (7, 48), (9, 32), (14, 24), (19, 12)]


def sylph(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    body = area(SYLPH)
    hair = lambda c: c[2] > c[0] * 1.2
    pic = toned(first, body, lambda t: fairy.STORM(min(1.0, t * 0.96)), hair)
    dress = area([(16, 41), (22, 41), (33, 47), (43, 41), (44, 52), (50, 64), (14, 64), (17, 52)])
    pic = toned(pic, ImageChops.multiply(body, dress), lambda t: fairy.STORM(min(1.0, t * 0.82)))
    arcs = []
    for number, at, size, angle in ((2, (30, 58), 0.9, 75), (5, (45, 52), 0.75, 200), (4, (9, 54), 0.7, 20)):
        im, pivot = fairy.spark(number)
        arcs.append(place(*(lambda p: (p[0], TWO, p[1]))(big((im, pivot))), at, size, angle))
    arcs = relight(layered(*arcs), (150, 226, 255), (186, 222, 255), 0.5)
    arcs.putalpha(ImageChops.multiply(arcs.getchannel("A"), area([(0, 40), (16, 40), (18, 50), (42, 50), (44, 36), (58, 36), (58, 64), (0, 64)])))
    MASK[0] = body          # the small picture has no room for single sparks
    out = pic.convert("RGBA")
    out.alpha_composite(arcs)
    return out.convert("RGB")


# ------------------------------------------------------------------------------------- Thorn seer
SEER = [(25, 4), (30, 2), (36, 4), (41, 11), (42, 19), (48, 26), (50, 37), (54, 48), (53, 58), (52, 64), (0, 64), (0, 60), (8, 52), (14, 42), (10, 40), (15, 32), (21, 26), (23, 18), (22, 10)]
BRANCHES = [(16, 2.4), (18.4, 2.6), (27, 10.6), (31, 12.6), (28.6, 8), (28.4, 4.6), (30.4, 4.4), (33, 7.4), (37.6, 6), (41.4, -1), (45.6, -1), (45.4, 3), (42.4, 7),
            (42.6, 16), (39, 20), (35, 20.4), (32, 24), (26, 20.6), (21, 17.4), (21.4, 14), (24, 13.6), (19.4, 9)]


def seer(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    body = area(SEER)
    low = area([(5, 64), (5, 57), (9, 50), (13, 41), (17, 37), (24, 36), (31, 34.6), (37, 35), (42, 37.4), (51, 44), (54, 50), (54, 64)])
    pic = toned(first, ImageChops.multiply(body, low), lambda t: fairy.IVY(min(1.0, t * 1.1)))
    pic, body = moved(pic, body, 0, 10)
    wood = part(24, BRANCHES)
    crown = layered(place(wood, TWO, (33, 19), (36, 17), 0.72, 30), place(wood, TWO, (33, 19), (28.6, 16), 0.72, -14, False))
    crown = relight(crown, (14, 44, 150), (150, 112, 84), 0.3)
    MASK[0] = lighter(body, crown)
    return behind(pic, crown, body, rim=0.25)


# ------------------------------------------------------------------------------------ Thorn queen
QUEEN = [(12, 12), (14, 4), (22, 1), (31, 2), (36, 12), (36, 22), (42, 30), (47, 40), (49, 46), (53, 41), (58, 45), (58, 64), (0, 64), (0, 30), (8, 27), (12, 22)]
HORSE = [(21, 64), (26, 56.5), (34, 49.6), (45, 45.6), (52, 39), (58, 44), (58, 64)]


def queen(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    body, horse = area(QUEEN), area(HORSE)
    grey = lambda c: max(c) - min(c) < 46 and c[2] > c[0] * 0.86
    armour = area([(21, 29), (33, 29), (36, 39), (41, 45), (40, 64), (0, 64), (0, 38), (9, 38), (13, 42), (19, 40)])
    pic = toned(first, ImageChops.subtract(armour, horse), lambda t: fairy.CRIMSON(min(1.0, t * 1.02)), lambda c: max(c) - min(c) < 42 and c[2] > c[0] * 0.76 and luma(c) > 20)
    pic = toned(pic, area([(13, 48), (20, 51), (30, 51), (32, 49), (22, 60), (19, 64), (13, 64)]), lambda t: fairy.CRIMSON(min(1.0, t * 1.02)), lambda c: c[0] < c[2] * 1.6 and c[1] < c[0] * 1.04)
    pic = toned(pic, horse, lambda t: fairy.BLACK(t * 0.95), grey)
    teal = lambda c: c[2] > c[0] * 1.3 and c[1] > c[0] * 1.2
    pic = toned(pic, horse, lambda t: fairy.CRIMSON(min(1.0, t * 1.2)), teal)
    pic, body = moved(pic, body, 0, 9)
    sheet = Sheet()
    f = FINE
    for x, y, tall, lean, bend in ((13.2, 18, 8, -7, 3), (37.4, 18, 7, 8, -3), (16, 16, 12.6, -7, 2), (34.4, 16, 11, 5, 4), (19.6, 14.6, 10, -1, -3), (30.6, 14.6, 13.6, 5, -2), (24.6, 14, 14, -2, 4), (27.6, 14, 8, 3, 1)):
        for (i, j), (t, across) in fairy.grown([(0, 0), (lean * 0.3 * f + bend * f, -tall * 0.5 * f), (lean * f, -tall * f)], lambda t: (1.9 * (1 - t) ** 0.8 + 0.2) * f, (x * f, y * f), 0).items():
            sheet.put(i, j, fairy.THORN(max(0.0, min(1.0, 0.4 - 0.5 * across + 0.3 * t + 0.34 * (noise(i // 4, j // 5, "thorn") - 0.5)))))
    for turn in (1, -1):            # two briars wound round each other
        for (i, j), (t, across) in fairy.grown([(-12.6 * f, 3.4 * f), (-8 * f, (-3 + 4 * turn) * f), (0, (-3 - 5 * turn) * f), (8 * f, (-3 + 4 * turn) * f), (12.6 * f, 3.4 * f)], lambda t: 1.05 * f, (25.3 * f, 14.6 * f), 0).items():
            sheet.put(i, j, fairy.THORN(max(0.0, min(1.0, 0.42 - 0.5 * across + 0.4 * (noise(i // 5, j // 4, "briar") - 0.5)))))
    crown = sheet.done()
    MASK[0] = lighter(body, crown)
    return front(pic, crown, cast=0.5, rim=0.4)


# ----------------------------------------------------------------------------------- Evening glow
AURORA = [(15, 6), (22, 2), (36, 1), (41, 6), (48, 12), (58, 14), (58, 38), (48, 38), (44, 44), (50, 64), (2, 64), (9, 50), (8, 42), (0, 40), (0, 32), (12, 26), (15, 16)]
WING = [(41.6, 29), (43.4, 15), (47, 3), (50, -1), (59, -1), (59, 30), (52, 38), (45, 42), (41, 41)]


def aurora(rec, figure, scenery, archive):
    first = ORIGINAL[0].convert("RGB")
    body = area(AURORA)
    wings = area([(0, 6), (16, 24), (14, 30), (8, 50), (0, 52)], [(58, -1), (48, 2), (50, 12), (46, 24), (40, 34), (40, 46), (58, 46)])
    rise = lambda v, low, high: max(0.0, min(1.0, (v - low) / (high - low)))
    pink = Image.new("L", TWO)              # by degrees: between the strands of her hair every pixel is a little of both
    pink.putdata([round(255 * rise(r / max(g, 1), 1.04, 1.16) * rise(b / max(g, 1), 0.78, 0.94) * rise(r, 90, 140)) for r, g, b in first.getdata()])
    pic = toned(first, ImageChops.multiply(wings, pink), lambda t: fairy.SUNSET(t * 0.92))
    dress = area([(18, 39), (26, 38), (34, 41), (38, 38), (46, 41), (47, 48), (44, 56), (46, 64), (18, 64), (20, 54), (17, 48)])
    for y in range(36, 64):
        row = ImageChops.multiply(dress, area([(0, y), (58, y), (58, y + 1), (0, y + 1)]))
        down = max(0.0, min(1.0, (y - 41) / 22))
        pic = toned(pic, row, lambda t: [a + (b - a) * down for a, b in zip(fairy.PEACH(t * 0.92), fairy.VIOLET(t * 0.95))])
    wing = part(132, WING)
    fire = layered(place(wing, TWO, (44, 36), (45, 30), 0.95, 14), place(wing, TWO, (44, 36), (13, 31), 0.95, -20, True))
    fire = relight(fire, (36, 100, 170), (226, 128, 62), 0.45)
    MASK[0] = lighter(body, fire)
    return behind(pic, fire, body, rim=0.3)


LARGE = {"ftNightFae": fae, "ftRedCap": redcap, "ftDuskStag": stag, "ftStormSylph": sylph, "ftThornSeer": seer, "ftThornQueen": queen, "ftDuskAurora": aurora}
# the part of the large portrait shown on the small one
SMALL = {"ftNightFae": (4, 2, 54, 52), "ftRedCap": (1, 0, 56, 55), "ftDuskStag": (4, 0, 56, 52), "ftStormSylph": (0, 0, 56, 56), "ftThornSeer": (7, 0, 57, 50),
         "ftThornQueen": (0, 2, 56, 58), "ftDuskAurora": (2, 0, 58, 56)}

portraits.LARGE.update(LARGE)
portraits.SMALL.update(SMALL)
