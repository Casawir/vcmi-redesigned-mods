"""Portraits of the Factory and Bulwark units; the rules are those of portraits.py.

Their scenery is put together from all portraits of the town, so a unit can be moved down to make room above it."""
import functools
import math

from PIL import Image, ImageChops, ImageFilter

from . import highlands, hota, portraits
from .engine import luma, noise
from .hota import quill
from .portraits import MASK, ORIGINAL, SCENERY, behind, cut, layered, place, polygon, relight
from .portraits2 import TWO, area, big, fan, front, lighter, part
from .portraits3 import repainted
from .units import RAMPS, ramp
from .wilds import parts_of

NEAR = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


def scenery_of(images):
    """The scenery common to portraits of one town: for each pixel the colour that most of them agree on. Where fewer
    than a quarter do, units always stand there, and the pixel is filled from its neighbours."""
    size = images[0].size
    columns = list(zip(*(image.convert("RGB").getdata() for image in images if image.size == size)))
    alike = lambda a, b: max(abs(p - q) for p, q in zip(a, b)) < 14
    out, missing = Image.new("RGB", size), set()
    for n, column in enumerate(columns):
        best = max((sum(alike(c, d) for d in column), c) for c in sorted(set(column)))[1]
        near = [c for c in column if alike(best, c)]
        p = n % size[0], n // size[0]
        out.putpixel(p, tuple(round(sum(c[i] for c in near) / len(near)) for i in range(3)))
        if len(near) < max(4, len(column) / 4):
            missing.add(p)
    good = {(x, y) for y in range(size[1]) for x in range(size[0])} - missing
    for part in parts_of(good)[1:]:         # specks in the middle of the units
        if len(part) < 12:
            missing |= part
    while missing:
        ready = {}
        for x, y in missing:
            near = [out.getpixel(q) for i, j in NEAR if 0 <= (q := (x + i, y + j))[0] < size[0] and 0 <= q[1] < size[1] and q not in missing]
            if len(near) > 2:
                ready[x, y] = near
        if not ready:
            break
        for p, near in ready.items():
            grain = 0.97 + 0.06 * noise(p)
            out.putpixel(p, tuple(min(255, round(sum(c[i] for c in near) / len(near) * grain)) for i in range(3)))
        missing -= ready.keys()
    return out


def cut_out(picture, scenery, limit=20):
    """Mask of the unit: the largest connected part that differs from the scenery, without holes."""
    red, green, blue = ImageChops.difference(picture.convert("RGB"), scenery).split()
    mask = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda v: 255 if v > limit else 0)
    mask = mask.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    w, h = mask.size
    unit = parts_of((x, y) for y in range(h) for x in range(w) if mask.getpixel((x, y)))[0]
    rest = parts_of((x, y) for y in range(h) for x in range(w) if (x, y) not in unit)
    unit |= {p for part in rest if len(part) < 14 for p in part}
    out = Image.new("L", mask.size)
    for p in unit:
        out.putpixel(p, 255)
    return out


def start(rec, down=0, add=(), drop=(), own=(), paint=()):
    """The repainted unit before its scenery, moved down to make room above it. add, drop: outlines of what the comparison
    with the scenery missed or took for the unit; own: outlines that keep the town's colours; paint: the only ones
    that do not. Returns the picture and the mask of the unit."""
    first = ORIGINAL[0].convert("RGB")
    figure = cut_out(first, SCENERY[0])
    if add:
        figure = ImageChops.lighter(figure, area(*add))
    if drop:
        figure = ImageChops.subtract(figure, area(*drop))
    new = area(*paint) if paint else figure
    if own:
        new = ImageChops.subtract(new, area(*own))
    pic = Image.composite(rec.convert("RGB"), first, ImageChops.multiply(new, figure))
    if not down:
        return pic, figure
    out, mask = SCENERY[0].convert("RGB").copy(), Image.new("L", TWO)
    out.paste(pic, (0, down), figure)
    mask.paste(figure, (0, down))
    return out, mask


def sunk(rec, down, sky=None, **outlines):
    """start() with the whole picture moved down, scenery too, so that nothing has to be filled in behind the unit. The
    rows that come free at the top mirror the scenery below them. sky: first column of plain sky, not mirrored, for
    there the mirrored cloud would show."""
    first = ORIGINAL[0].convert("RGB")
    pic, figure = start(rec, **outlines)
    out, mask = Image.new("RGB", TWO), Image.new("L", TWO)
    out.paste(pic, (0, down))
    mask.paste(figure, (0, down))
    bare = SCENERY[0].convert("RGB").copy() if sky else beside(first, figure.filter(ImageFilter.MaxFilter(5)), down + 1)
    side = [[sum(SCENERY[0].getpixel((x, 0))[n] for x in range(x0, x0 + 4)) / 4 for n in range(3)] for x0 in (24, 54)]
    for y in range(down):
        near = (y / down) ** 2
        for x in range(58):
            if sky and x >= sky:
                t, grain = max(0, min(1, (x - 24) / 32)), 0.985 + 0.03 * noise(x, y)
                c = [(a + (b - a) * t) * grain for a, b in zip(*side)]
            else:
                c = bare.getpixel((x, 14 - abs(14 - (down - y))))        # further down there is the tower
                if not sky:         # and run into the first row of the picture
                    c = [a + (b - a) * near for a, b in zip(c, first.getpixel((x, 0)))]
            out.putpixel((x, y), tuple(min(255, round(v)) for v in c))
    return out, mask


def beside(picture, unit, rows):
    """The first rows of a portrait with the unit replaced by the scenery beside it, mirrored."""
    out = picture.copy()
    for y in range(rows):
        free = [x for x in range(58) if not unit.getpixel((x, y))]
        for x in range(58) if free else ():
            if x not in free:
                edge = min(free, key=lambda f: abs(f - x))
                for q in (2 * edge - x, edge - (x - edge) // 2, edge):
                    if q in free:
                        out.putpixel((x, y), picture.getpixel((q, y)))
                        break
    return out


# Flames held by the Gog and the Magog: outline, the part without holes, the foot
FIRE = {46: ([(16, 22), (18.4, 22), (21, 27), (21.4, 41), (19, 44), (15, 44), (13, 41), (13, 30)], [(17, 30), (18, 30), (19, 36), (19, 41), (15, 41), (15, 34)], (17, 42)),
        47: ([(49, 25), (52, 25), (57, 34), (57, 48), (53, 50.5), (45, 50.5), (42, 47), (44, 36)], [(50.5, 29), (52, 34), (54, 40), (54, 49), (45, 49), (45, 44), (47.4, 36)], (49, 49))}


@functools.lru_cache(maxsize=None)
def flame(number, colours=None):
    """The painted flame of a game portrait without the dark ground behind it, at Z times the size, and its foot.
    colours: a name in RAMPS for a flame of another colour."""
    outline, inside, foot = FIRE[number]
    im = part(number, outline)
    full = polygon(TWO, inside).filter(ImageFilter.GaussianBlur(4))
    step = lambda v, low, high: max(0.0, min(1.0, (v - low) / (high - low)))
    out = []
    top, tall = min(y for _, y in outline) * 8, (foot[1] - min(y for _, y in outline)) * 8
    for n, ((r, g, b, a), f) in enumerate(zip(im.getdata(), full.getdata())):
        hot = max(step(r, 140, 215) * step(r - b, 50, 130) * step(g, 25, 80), f / 255)
        c = RAMPS[colours](step(luma((r, g, b)), 70, 235) ** 1.7) if colours else (r, g * 0.86, b)
        cool = 0 if colours else 0.75 * step(1 - (n // im.width - top) / tall, 0.05, 0.95)      # orange towards the tip
        c = [v + (w - v) * cool for v, w in zip(c, (232, 96, 12))]
        out.append((*(round(v) for v in c), round(a * hot)))
    im.putdata(out)
    return im, foot


def fire(*flames, colours=None, soft=0.94):
    """Painted flames as (portrait, foot, size, angle, mirrored), a little transparent."""
    drawn = [place(im, TWO, foot, at, size, angle, mirror) for number, at, size, angle, mirror in flames
             for im, foot in (flame(number, colours),)]
    out = layered(*drawn)
    out.putalpha(out.getchannel("A").point(lambda v: round(v * soft)))
    return out


def lit(picture, flames, figure, colour, amount=0.5):
    """The light of the flames on the metal round them."""
    near = ImageChops.multiply(flames.getchannel("A").filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, round(v * 2 * amount))), figure)
    bright = ImageChops.add(picture, ImageChops.multiply(picture, Image.new("RGB", TWO, colour)))
    return Image.composite(bright, picture, near)


# ------------------------------------------------------------------------------------- Factory
def sharpshooter(rec, figure, scenery, archive):
    pic, figure = start(rec, paint=[[(16, 28), (48, 28), (46, 40), (41, 52), (42, 64), (14, 64), (19, 48)]])
    items = []
    for colour, at, angle, size in (((138, 58, 36), (37.5, 12), 66, 0.25), ((176, 128, 74), (36.5, 11.5), 40, 0.27)):
        im, pivot = quill(colour, 0.6)
        items.append(((big((im, None))[0], pivot), at, size, angle))
    feathers = fan(items, TWO, (34, 92, 190))
    MASK[0] = lighter(figure, feathers)
    return front(pic, feathers, cast=0.4, rim=0.2)


def saboteur(rec, figure, scenery, archive):
    pic, figure = start(rec)
    im, (px, py) = hota.dynamite()
    sticks = relight(place(im, TWO, (px / 8, py / 8), (12.5, 43), 0.86, -12), (18, 52, 150), (150, 44, 34), 0.25)
    MASK[0] = lighter(figure, sticks)
    return behind(pic, sticks, figure, rim=0.25)


HORN = [(9, -1), (14, -1), (18, 3.6), (26, 4), (32, 7), (33, 11), (28, 12), (22, 10.4), (15, 9.4), (11, 5)]      # of portrait 57


def horn(at, size, angle, mirror=False):
    """The horn of the Arch Devil, its root on `at`; at angle 0 it points to the left, mirrored to the right."""
    return place(part(57, HORN, horn=True), TWO, (31, 9), at, size, angle, mirror)


def armadillo(rec, figure, scenery, archive):
    pic, figure = start(rec, 5, own=[[(33, 45), (43, 45), (43, 54), (38, 58), (33, 53)]], drop=[[(44, 44), (59, 36), (59, 65), (40, 65), (40, 58), (44, 54)]])
    spikes = []
    for a in (-84, -58, -32, -8, 14, 38, 64):       # round the edge of the frill, pointing outwards
        root = 36 + 21 * math.sin(math.radians(a)), 36 - 20 * math.cos(math.radians(a))
        spikes.append(horn(root, 0.72, a + 108 if a < 0 else a - 108, a > 0))
    spikes = relight(layered(*spikes), (58, 162, 244), (214, 196, 166), 0.4)
    MASK[0] = lighter(figure, spikes)
    return behind(pic, spikes, figure)


def automaton(rec, figure, scenery, archive):
    pic, figure = sunk(rec, 13, sky=18)
    flames = fire((46, (18, 17), 0.55, 16, False), (46, (13, 17), 0.5, -16, True), (47, (15.5, 17.4), 0.66, -4, False), colours="cold")
    pic = lit(pic, flames, figure, (90, 170, 255))
    MASK[0] = lighter(figure, flames)
    out = pic.convert("RGBA")
    out.alpha_composite(flames)
    return out.convert("RGB")


def devourer(rec, figure, scenery, archive):
    """The ridge of spines along its back, under the edge of the skin."""
    pic, figure = start(rec, drop=[[(-1, 38), (14, 38), (22, 50), (20, 58), (8, 65), (-1, 65)], [(26, 58), (28, 46), (38, 44), (38, 52), (30, 60)]])
    first = ORIGINAL[0].convert("RGB")
    for y in range(34):             # sky that the comparison took for the edge of its back
        for x in range(24, 58):
            if y < 0.73 * (x - 26) + 6 and figure.getpixel((x, y)) and first.getpixel((x, y))[1] > 95:
                figure.putpixel((x, y), 0)
                pic.putpixel((x, y), first.getpixel((x, y)))
    large = Image.new("RGBA", (58 * 8, 64 * 8))
    tone = ramp((14, 12, 8), (52, 43, 28), (98, 82, 54), (150, 128, 88), (222, 202, 160))       # of its skin
    for cx, cy, tall in ((56.5, 26, 10), (50.5, 21.5, 12), (43.5, 16.5, 13), (36.5, 11.5, 12), (30, 7, 8.5)):
        for j in range(-16 * 8, 8 * 8):
            for i in range(-8 * 8, 16 * 8):
                x, y = i / 8, j / 8
                up, side = 0.6 * x - 0.8 * y, 0.8 * x + 0.6 * y
                t = (up + 2) / (tall + 2)
                if not 0 <= t <= 1:
                    continue
                across = (side - 0.5 * tall * t * t) / (3.7 * (1 - t) ** 0.85 + 0.25)
                p = round(cx * 8) + i, round(cy * 8) + j
                if abs(across) <= 1 and 0 <= p[0] < 464 and 0 <= p[1] < 512:
                    l = 0.36 + 0.26 * across - 0.2 * max(0, abs(across) - 0.7) / 0.3 + 0.42 * t * t + 0.2 * (noise(p[0] // 8, p[1] // 8) - 0.5)
                    large.putpixel(p, (*tone(max(0.0, min(1.0, l))), 255))
    spines = large.convert("RGBa").resize(TWO, Image.Resampling.BOX).convert("RGBA")
    MASK[0] = lighter(figure, spines)
    return behind(pic, spines, figure, contact=0.5, rim=0.45)


def duelist(rec, figure, scenery, archive):
    pic, figure = start(rec)
    red = lambda c: c[0] > c[1] * 1.5 and c[0] > c[2] * 1.35 and c[0] > 50
    before = ORIGINAL[0].convert("RGB")
    pic = repainted(pic, lambda x, y, c: [min(255, 30 + luma(before.getpixel((x, y))) * 1.8)] * 3 if x < 30 and y < 21 and red(before.getpixel((x, y))) else None)
    plume = part(13, [(11, 5), (14, 3.6), (18, 4.4), (20, 7), (19, 9.6), (17, 11), (16, 16), (16.4, 22), (14, 27), (11, 25), (10, 17), (10, 9)])
    plume = relight(place(plume, TWO, (18.5, 8), (27, 15), 1.25, 34), (76, 182, 252), (226, 228, 236), 0.7)
    MASK[0] = lighter(figure, plume)
    return front(pic, plume, cast=0.5, rim=0.35)


def couatl(rec, figure, scenery, archive):
    pic, figure = start(rec, own=[[(36, 36), (42, 38), (49, 50), (46, 58), (38, 50)]], drop=[[(15, 44), (28, 42), (32, 50), (26, 62), (16, 55)]])
    items = []
    for n, a in enumerate(range(-104, 1, 13)):
        im, pivot = quill(((16, 110, 104), (30, 146, 116))[n % 2], 0.5, 0.92)
        r = math.radians(a)
        items.append(((big((im, None))[0], pivot), (31 + 9 * math.sin(r), 27 - 9 * math.cos(r)), (0.33, 0.27)[n % 2], a))
    plumes = fan(items, TWO, (20, 74, 184))
    face = area([(30, 0), (58, 0), (58, 64), (30, 64), (24, 38), (22, 33), (24, 27), (29, 22), (31, 12)])
    MASK[0] = lighter(figure, plumes)
    return Image.composite(pic, front(pic, plumes, cast=0.5, rim=0.25), face)


def chimney(archive):
    """A steel smokestack, its mouth at the right: the pipe the town's Saboteur is made from wears on the head."""
    hat = archive(PIPE)
    return cut(hat, polygon(TWO, [(13, 2), (45, 4), (52, 6.5), (53.6, 11), (53.2, 15), (46, 14), (43, 10.5), (11, 8.5)]))


PIPE = "sprites/hota/factory/creatures/iconslarge/cprl004f.png"


def dreadnought(rec, figure, scenery, archive):
    """Two thick smokestacks close together behind the shoulder; their fires join into one, blown to the right."""
    pic, figure = sunk(rec, 19, sky=18)
    pipe = chimney(archive)
    far, near = (relight(place(pipe, TWO, (49, 8), at, size, -90), (16, 56, 150), (100, 102, 110), 0.7) for at, size in (((25.5, 13), 0.72), ((14.5, 15.4), 0.9)))
    first = fire((46, (27.6, 16), 0.62, 20, True), (46, (23.4, 16), 0.46, -8, False), (47, (25.5, 16.8), 0.52, 10, False))
    second = fire((46, (17.6, 19), 0.72, 22, True), (46, (11.4, 19), 0.62, -8, False), (47, (14.5, 19.8), 0.7, 8, False))
    for stack, flames in ((far, first), (near, second)):
        pic = behind(pic, stack, figure)
        rim = ImageChops.multiply(stack.getchannel("A"), area([(8, 17), (10, 18.6), (14.5, 19.4), (19, 18.6), (21, 17), (21, 40), (8, 40)] if stack is near else [(19, 14), (22, 15.6), (25.5, 16.2), (29, 15.6), (32, 14), (32, 40), (19, 40)]))
        flames.putalpha(ImageChops.multiply(flames.getchannel("A"), ImageChops.invert(rim)))       # they burn inside the mouth
        over = pic.convert("RGBA")
        over.alpha_composite(flames)
        pic = lit(Image.composite(pic, over.convert("RGB"), figure), flames, lighter(figure, stack), (255, 130, 40), 0.7)
    MASK[0] = lighter(figure, far, near, first, second)
    return pic


# ------------------------------------------------------------------------------------- Bulwark
def kobold(rec, figure, scenery, archive):
    pic, figure = start(rec)
    im, pivot = big(highlands.round_shield())
    shield = relight(place(im, TWO, pivot, (46.5, 19), 0.98, 6), (30, 88, 208), (150, 112, 74), 0.4)
    MASK[0] = lighter(figure, shield)
    return behind(pic, shield, figure, rim=0.3)


def ram(rec, figure, scenery, archive):
    pic, figure = start(rec, add=[[(20, 40), (58, 40), (58, 64), (12, 64), (14, 40)]], drop=[[(-1, 30), (8, 34), (9, 42), (12, 50), (12, 65), (-1, 65)], [(18, -1), (32, -1), (27, 5), (22, 9)]])
    before = ORIGINAL[0].convert("RGB")
    near, far = area([(26, 21), (36, 15), (47, 20), (48, 32), (42, 42), (30, 41), (25, 34), (30, 33), (36, 37), (41, 30), (38, 22), (30, 25)]), \
        area([(15, 24), (15, 8), (24, 4), (34, -1), (48, -1), (58, 8), (58, 24), (52, 24), (52, 14), (44, 8), (34, 8), (28, 14), (24, 22)])

    def colour(x, y, c):
        if not figure.getpixel((x, y)):
            return None
        o = before.getpixel((x, y))
        pale = o[0] > o[2] * 1.12 and o[0] > 40
        for ring_of, cx, cy in ((near, 37, 29), (far, 38, 24)):
            if ring_of.getpixel((x, y)) > 127 and (pale or ring_of is far and max(o) - min(o) < 40 and luma(o) > 50 and y < 22):
                ring = math.degrees(math.atan2(y - cy, x - cx)) % 45 < 11
                return RAMPS["brass" if ring else "iron"](min(1, luma(o) / 235))
        away = math.hypot((x - 24) / 17, (y - 46) / 26) + 0.3 * (noise(x // 2, y // 6) - 0.5)
        if y > 30 and away < 1:
            k = 0.34 + 0.66 * max(0, away - 0.7) / 0.3
            return [v * k for v in c]
        return None
    MASK[0] = figure
    return repainted(pic, colour)


def frost_elf(rec, figure, scenery, archive):
    pic, figure = start(rec, 9)
    im, pivot = big(hota.crystals((150, 214, 236)))
    crest = relight(place(im, TWO, pivot, (21.5, 22), 0.92, -8), (54, 150, 246))
    helmet = area([(26, 8), (31, 8), (30, 18), (36, 25), (40, 40), (12, 40), (18, 28), (24, 19)])
    MASK[0] = lighter(figure, crest)
    return behind(pic, crest, helmet)


def yeti(rec, figure, scenery, archive):
    pic, figure = start(rec, 9)
    horns = relight(layered(horn((44, 20), 0.95, -18, True), horn((29, 21), 1.15, 14)), (18, 52, 168), (60, 58, 62), 0.8)
    MASK[0] = lighter(figure, horns)
    return behind(pic, horns, figure)


def shaman(rec, figure, scenery, archive):
    """The horns of the town's Argali instead of the antlers."""
    pic, figure = start(rec, own=[[(26, 27), (40, 26), (40, 40), (30, 49), (25, 44)], [(-1, 28), (24, 32), (25, 50), (22, 65), (-1, 65)]],
                        drop=[[(-1, -1), (59, -1), (59, 25), (46, 24), (37, 21), (30, 20), (25, 22), (23, 28), (18, 33), (13, 31), (-1, 27)]])
    pic = Image.composite(pic, SCENERY[0], figure)
    ring = cut(archive(ARGALI), polygon(TWO, [(25, 21), (31, 17), (38, 16.6), (44, 20), (46.6, 26), (46.4, 33), (43, 38.6), (36, 41), (30, 39.4), (26.6, 35),
                                            (26, 30), (29.6, 29), (31, 34), (35.6, 37.4), (40, 34), (41.4, 28), (39, 23), (34, 21.4), (28, 25)]))
    near, far = (relight(place(ring, TWO, (28, 22), at, size, angle, mirror), tone, (214, 190, 152), 0.25)
                 for at, size, angle, mirror, tone in (((38, 23), 0.82, 0, False, (52, 144, 232)), ((28, 22), 0.6, 8, True, (36, 104, 180))))
    MASK[0] = lighter(figure, near, far)
    return front(behind(pic, far, figure), near, cast=0.6, rim=0.4)


ARGALI = "sprites/hota/bulwark/creatures/iconslarge/argali.png"


def mammoth(rec, figure, scenery, archive):
    pic, figure = start(rec, own=[[(3, 65), (3, 56), (8, 46), (15, 45), (14, 65)]])
    tusks = [relight(horn(at, size, angle, True), tone, (214, 188, 146), 0.4)
             for at, size, angle, tone in (((38, 41), 0.9, 4, (40, 110, 190)), ((32, 53), 1.3, 2, (54, 142, 230)))]
    tusks = layered(*tusks)
    MASK[0] = lighter(figure, tusks)
    return behind(pic, tusks, figure)


def jotunn(rec, figure, scenery, archive):
    pic, figure = start(rec)
    before = ORIGINAL[0].convert("RGB")
    wings = area([(21, -1), (32, -1), (37, 13), (36, 22), (34, 30), (28, 24), (24, 10)], [(45, -1), (59, -1), (59, 17), (54, 18), (48, 25), (43, 26), (42, 21), (46, 12)])
    brown = lambda c: c[0] > c[2] * 1.12
    spots_ = [luma(before.getpixel((x, y))) for x in range(58) for y in range(64) if wings.getpixel((x, y)) > 127 and brown(before.getpixel((x, y)))]
    low, high = sorted(spots_)[len(spots_) // 12], sorted(spots_)[-len(spots_) // 12]

    def ice(x, y, c):
        o = before.getpixel((x, y))
        if wings.getpixel((x, y)) > 127 and brown(o):
            return RAMPS["glacier"](max(0, min(1, (luma(o) - low) / (high - low))))
        return None
    pic = repainted(pic, ice)
    im, pivot = big(hota.crystals((140, 206, 238)))
    crystals = relight(place(im, TWO, pivot, (54, 47), 0.8, 14), (50, 140, 244))
    MASK[0] = lighter(figure, crystals)
    return front(pic, crystals, cast=0.5, rim=0.3)


LARGE = {"halflingSharpshooter": sharpshooter, "saboteur": saboteur, "bastionArmadillo": armadillo, "guardianAutomaton": automaton,
         "duneDevourer": devourer, "duelist": duelist, "azureCouatl": couatl, "bulwarkDreadnought": dreadnought,
         "koboldGuard": kobold, "warRam": ram, "frostElf": frost_elf, "yetiBerserker": yeti, "warShaman": shaman, "ragingMammoth": mammoth,
         "glacierJotunn": jotunn}
SMALL = {name: (2, 0, 58, 56) for name in LARGE}
portraits.LARGE.update(LARGE)
portraits.SMALL.update(SMALL)
