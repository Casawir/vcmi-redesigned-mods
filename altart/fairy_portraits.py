"""Portraits of the Fairy units; the rules are those of portraits.py."""
from PIL import Image, ImageChops, ImageFilter

from . import fairy, portraits
from .engine import luma, noise
from .hota import quill
from .portraits import MASK, ORIGINAL, SCENERY, behind, layered, place, relight
from .portraits2 import TWO, area, big, fan, front, lighter, part
from .portraits4 import beside
from .units import ramp

SKIN = ramp((22, 22, 14), (60, 66, 44), (104, 114, 82), (148, 156, 116), (194, 198, 160))        # grey-green, warm as the painting
CLOTH = ramp((22, 10, 10), (54, 18, 16), (92, 30, 24), (126, 46, 34), (166, 84, 62))       # the painted cap, duller than in battle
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


CHEEK = [(25, 21), (36, 21), (38, 28), (35, 34), (27, 34), (24, 28)]
FIST = [(42, 28), (49, 28), (53, 33), (51, 39), (45, 40), (41, 35)]
HAND = [(20, 44), (35, 44), (38, 52), (31, 56), (20, 53)]


def filled(picture, mask):
    """The masked pixels of the sky taken from the background of the town's portraits, which is the same painting.
    Right of the middle that background is patched over, so its left half is mirrored there."""
    scene, out = SCENERY[0].convert("RGB"), picture.copy()
    for y in range(22):
        for x in range(TWO[0]):
            if mask.getpixel((x, y)):
                colour, grain = scene.getpixel((x if x < 30 else 59 - x, y)), 10 * (noise(x, y, "sky") - 0.5)
                out.putpixel((x, y), tuple(max(0, min(255, round(v + grain))) for v in colour))
    return out


def redcap(rec, figure, scenery, archive):
    """The hat becomes a slumped cap in the same place, with the grain of the painting; the face under it is shaved."""
    first = ORIGINAL[0].convert("RGB")
    hat, body = area(HAT), area(REDCAP)
    bare = filled(first, hat.filter(ImageFilter.MaxFilter(3)))       # the sky where the old hat was
    pic = Image.composite(bare, first, hat.filter(ImageFilter.MaxFilter(3)))
    pic = Image.composite(rec.convert("RGB"), pic, ImageChops.subtract(body, hat))
    # the beard goes: close to the face it is the jaw, elsewhere the coat; the skin turns grey-green
    inside = [(x, y) for y in range(20, 64) for x in range(58) if body.getpixel((x, y)) > 127]
    beard = {p for p in inside if p[1] < 46 and fairy.bearded(first.getpixel(p))}
    # the lit cheek and knuckles are cream: by colour they count only on the face and the two hands
    bright = area(CHEEK, FIST, HAND)
    skin = {p for p in inside if p not in beard
            and (fairy.fleshed(first.getpixel(p)) or bright.getpixel(p) > 127 and fairy.lit(first.getpixel(p)))}
    face = {p for p in skin if p[1] < 34 and 18 < p[0] < 40}
    jaw = {p for p in beard if p[1] < 33 and any(q in face for q in fairy.around(p, 2))}
    coat = [p for p in inside if p not in beard and p not in skin and p[1] > 31]
    for p in skin:
        pic.putpixel(p, tuple(round(v) for v in SKIN(min(1.0, luma(first.getpixel(p)) / 250))))
    for x, y in beard - jaw:
        near = min(coat, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2 + 8 * noise(x, y, *q))
        pic.putpixel((x, y), tuple(round(v * (0.75 + 0.4 * noise(x, y, "coat"))) for v in rec.convert("RGB").getpixel(near)))
    for x, y in jaw:
        low = (x, y + 1) not in jaw | face
        calm = sum(luma(first.getpixel((x + i, y + j))) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
        v = 0.2 if low else 0.3 + calm / 320 + 0.05 * (noise(x, y, "jaw") - 0.5)
        pic.putpixel((x, y), tuple(round(c) for c in SKIN(min(0.72, v))))
    for p, colour in (((30, 25), (20, 24, 16)), ((31, 25), (238, 200, 66)), ((32, 25), (36, 40, 28))):      # a yellow eye
        pic.putpixel(p, colour)

    ear = Sheet()
    f = FINE
    shape = fairy.grown([(1 * f, 1 * f), (-5 * f, 0), (-11 * f, -6 * f)], lambda t: (3.0 * (1 - t) + 0.3) * f, (21 * f, 27 * f), 0)
    for (x, y), (t, across) in shape.items():
        v = 0.62 - 0.22 * across - 0.24 * (abs(across) < 0.4 and t < 0.65) + 0.14 * (noise(x // f, y // f, "ear") - 0.5)
        ear.put(x, y, SKIN(max(0.1, min(0.85, v))))

    # the cap: its crown where the hat stood, slumped to the back, the torn end behind his shoulder
    cap = area([(19, 20), (24, 19), (31, 18.4), (38.6, 19), (38.4, 14), (35, 9), (29, 6.4), (22, 7), (17, 10), (13, 15),
                (10.4, 22), (9, 29), (7, 35), (8.6, 33), (9.4, 38), (11.6, 32), (13.4, 35), (14, 28), (15.4, 22), (18, 17)])
    band = area([(18.4, 18.4), (28, 17.4), (39.4, 17.6), (39.6, 20.6), (36, 21.6), (33, 20.6), (27, 21.8), (23, 20.8), (18.6, 22)])
    whole = ImageChops.lighter(cap, band)
    grain = [[luma(first.getpixel((x, y))) for x in range(21, 37)] for y in range(4, 16)]
    middle = sorted(v for row in grain for v in row)[96]
    felt = Image.new("RGBA", TWO)
    for y in range(TWO[1]):
        for x in range(TWO[0]):
            if not whole.getpixel((x, y)):
                continue
            # light from the upper right; the folds run along the hanging end
            v = 0.5 + 0.2 * max(-1, min(1, (x - 25) / 12 - (y - 14) / 16))
            v -= 0.17 * (abs((x - 16) * 0.75 + (y - 13) * 0.66) < 0.9) + 0.14 * (abs((x - 26) - (y - 9) * 0.8) < 0.8 and y < 17)
            v *= 0.65 + 0.35 * min(1.6, grain[y % 12][x % 16] / middle)
            v += 0.16 * (noise(x, y, "felt") - 0.5)
            if band.getpixel((x, y)) > 127:
                v = 0.3 - 0.14 * (y > 19.5) + 0.2 * (noise(x, y, "band") - 0.5)
            felt.putpixel((x, y), (*(round(c) for c in CLOTH(max(0.04, min(0.95, v)))), whole.getpixel((x, y))))
    ears = ear.done()
    MASK[0] = lighter(body, felt, ears)
    return front(front(pic, felt, cast=0.45, rim=0.3), ears, cast=0.35, rim=0.35)       # the ear sticks out over the cap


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
    pic = toned(first, ImageChops.multiply(body, low), lambda t: fairy.EMERALD(min(1.0, t * 1.1)))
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


# --------------------------------------------------------------------------------------- Hesperid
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
