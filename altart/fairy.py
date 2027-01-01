"""The added elements of the Fairy units. Every part is cut out of a game picture or made of the unit's own pixels."""
import colorsys
import functools
import io
import math
import random

from PIL import Image

from . import defio, lod, pieces
from .engine import luma, noise, parts_of
from .hota import place, quill, spike
from .more import pixels, turned
from .units import ramp

SLOTS = {"ftRedCap": 64, "ftDuskStag": 208, "ftNightFae": 64, "ftThornSeer": 96, "ftThornQueen": 96, "ftDuskAurora": 112}      # palette entries for the new colours


# ------------------------------------------------------------------------------------ Night fairy
SILVER = ramp((26, 24, 40), (88, 86, 112), (164, 164, 190), (232, 234, 244))


def fae(key, layer, plain, ctx):
    """Silver hair and the feathered antennae of a moth."""
    x, y, angle, view = ctx.at
    for p in pixels(plain, lambda *c: blond(c), (x - 20, y - 14, x + 18, y + 26)):
        layer.put(*p, SILVER(min(1.0, luma(plain.rgb(*p)) / 215)))
    pair = ((-32, 0.18, 0.85), (32, 0.18, 1.0)) if view == "f" else ((62, 0.17, 0.75), (20, 0.19, 1.0))
    for lean, size, dim in pair:
        im, pivot = quill((150, 148, 176), 0.34, 1.0)
        layer.stamp(im, size, angle + lean, pivot, (x, y), behind=True, cover=0.3, tone=[v * dim for v in (44, 116, 200)])


def blond(c):
    return c[0] > c[2] * 1.3 and c[1] > c[2] * 1.12 and c[0] * 0.72 < c[1] < c[0] * 0.93


# ----------------------------------------------------------------------------------------- Redcap
FELT = ramp((14, 3, 5), (62, 8, 11), (116, 16, 18), (160, 34, 28), (194, 74, 56))


def curve(points, steps=40):
    """Points along a Bezier curve."""
    out = []
    for n in range(steps + 1):
        t, line = n / steps, list(points)
        while len(line) > 1:
            line = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(line, line[1:])]
        out.append(line[0])
    return out


def grown(points, radius, at, angle, least=0.5, steps=40):
    """Pixels of a shape that follows a curve: {(x, y): (along 0..1, across -1..1)}. radius(along): half its width."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    line = [(at[0] + i * c - j * s, at[1] + i * s + j * c) for i, j in curve(points, steps)]
    width = [radius(n / steps) for n in range(steps + 1)]
    ways = []
    for n in range(steps + 1):
        (x0, y0), (x1, y1) = line[max(0, n - 1)], line[min(steps, n + 1)]
        long = math.hypot(x1 - x0, y1 - y0) or 1
        ways.append(((x1 - x0) / long, (y1 - y0) / long))
    out, fine, most = {}, 3, max(width) + 1
    for y in range(int(min(y for _, y in line) - most), int(max(y for _, y in line) + most) + 1):
        for x in range(int(min(x for x, _ in line) - most), int(max(x for x, _ in line) + most) + 1):
            hits = []
            for k in range(fine * fine):
                i, j = x + (k % fine - 1) / fine, y + (k // fine - 1) / fine
                far, n = min(((px - i) ** 2 + (py - j) ** 2, m) for m, (px, py) in enumerate(line))
                if far <= width[n] ** 2:
                    (ux, uy), (px, py) = ways[n], line[n]
                    hits.append((n / steps, ((j - py) * ux - (i - px) * uy) / width[n]))
            if len(hits) >= fine * fine * least:
                out[x, y] = sum(t for t, _ in hits) / len(hits), sum(a for _, a in hits) / len(hits)
    return out


PALLID = ramp((14, 20, 16), (46, 62, 48), (84, 106, 80), (126, 148, 110), (176, 192, 156))     # grey-green skin


def hue_of(c):
    """Hue in degrees from -15 to 345, saturation and value."""
    h, s, v = colorsys.rgb_to_hsv(*(n / 255 for n in c))
    return (h * 360 + 15) % 360 - 15, s, v


def bearded(c):
    h, s, v = hue_of(c)
    return h < 28 and s >= 0.66 and v > 0.2


def fleshed(c):
    h, s, v = hue_of(c)
    return h < 30 and 0.15 <= s < 0.66 and v > 0.42


def lit(c):
    """Skin under the light of the cane or of the gold: yellow to cream."""
    h, s, v = hue_of(c)
    return h < 62 and 0.08 <= s < 0.7 and v > 0.6


def around(p, far=1):
    return ((p[0] + i, p[1] + j) for i in range(-far, far + 1) for j in range(-far, far + 1) if (i or j) and i * i + j * j <= far * far + 1)


CANE = {(137, 90, 75), (108, 81, 70), (105, 77, 49)}      # the browns of his cane; the shaded side of a hand has them too


def shave(layer, plain, at_head, glows):
    """Takes off his red beard and hair and turns his skin grey-green. What was beard close to the face becomes
    the jaw, what lay on the coat becomes coat, and what stood free against the ground goes.
    at_head(p): p is where his face is. glows(p): the skin at p is lit by the cane or the gold. Returns the pixels that went and the pixels of the face."""
    every = [(x, y) for y in range(plain.h) for x in range(plain.w) if plain.solid(x, y)]
    red = [part for part in parts_of(p for p in every if bearded(plain.rgb(*p)))
           if len(part) >= 14 and max(hue_of(plain.rgb(*p))[2] for p in part) > 0.5]
    beard = set().union(*red)
    warm = {p for p in every if p not in beard and fleshed(plain.rgb(*p))}
    flesh = {p for p in warm if plain.rgb(*p) not in CANE}
    skin = flesh | {p for p in warm - flesh if at_head(p) or any(q in flesh for q in around(p))}
    # Lit skin is as yellow as the gold: it counts on the face, and within two pixels of lit skin elsewhere
    glow = {p for p in every if p not in beard and lit(plain.rgb(*p))}
    skin |= {p for p in glow if at_head(p)}
    seeds = {p for p in skin if glows(p)}
    for _ in range(2):
        seeds |= {p for p in glow if any(q in seeds for q in around(p))}
    skin |= seeds
    face = set().union(*(part for part in parts_of(skin) if len(part) >= 6 and any(q in beard for p in part for q in around(p))))
    for p in skin:
        layer.put(*p, PALLID(min(1.0, luma(plain.rgb(*p)) / 250)))
    # flecks of hair too small to count as beard, bright in the light of the gold: they go the same way
    beard |= {p for p in every if p not in beard and p not in skin and bearded(plain.rgb(*p))
              and hue_of(plain.rgb(*p))[2] > 0.6 and any(q in face for q in around(p, 2))}
    jaw = {p for p in beard if any(q in face for q in around(p, 2))}
    coat = [p for p in every if p not in beard and p not in skin and luma(plain.rgb(*p)) > 28]
    gone, cloth = set(), {}
    for p in beard - jaw:
        near = min(coat, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2, default=p)
        empty = next((far for far in range(1, 9) if any(not plain.solid(*q) for q in around(p, far))), 9)
        if math.dist(p, near) <= empty + 1:
            cloth[p] = [v * (0.7 + 0.3 * noise(*p, "coat")) for v in layer.rgb(*near)]
        else:
            gone.add(p)
    for p, colour in cloth.items():
        layer.put(*p, colour)
    for x, y in jaw:
        low = any(q not in jaw and q not in face for q in ((x, y + 1), (x - 1, y)))      # the line of the jaw
        layer.put(x, y, PALLID(0.16 if low else min(0.72, 0.24 + luma(plain.rgb(x, y)) / 260)))
    for p in gone:
        layer.erase(*p)
    return gone, face | jaw


def pointed_ear(layer, at, angle):
    ear = grown([(1, 1), (-3.5, 1), (-8.5, -2.5)], lambda t: 2.3 * (1 - t) + 0.25, at, angle, least=0.45)
    for (x, y), (t, across) in ear.items():
        free = lambda i, j: (x + i, y + j) not in ear
        v = 0.08 if free(0, 1) or free(-1, 0) else 0.72 if free(0, -1) else 0.58 - 0.3 * (abs(across) < 0.4 and t < 0.6)
        layer.put(x, y, PALLID(v))


def redcap(key, layer, plain, ctx):
    """His top hat turned into the long soft cap of a redcap: it falls down his back, ends in two torn
    points and drips. It keeps the light and dark of the hat's own pixels. He loses his beard, and gets grey-green
    skin and a pointed ear."""
    x, y, angle, view = ctx.at
    # from 17.2 to 17.9 the anchor is the hat he has lifted off: he stands as in the first frame, and the ear goes by the face
    hat_off = view == "r" or key == "17.2"
    if hat_off:
        at_head = lambda p: 186 <= p[0] <= 204 and 192 <= p[1] <= 213
        glows = lambda p: math.dist(p, (x, y)) <= 13         # the hand with the hat
    else:
        middle = None if key.startswith("5.") else turned((x, y), 2, 6, angle)
        at_head = lambda p: middle is not None and math.dist(p, middle) <= 7.5
        glows = lambda p: key.split(".")[0] in ("11", "12", "13")
    gone, face = shave(layer, plain, at_head, glows)
    bare = (193, min((p[1] for p in face), default=203) + 4), 0
    if view == "r":             # the crown of the hat is hidden: it only changes colour
        pointed_ear(layer, *bare)
        for p in pixels(plain, lambda r, g, b: g > r * 1.08 and g > b * 1.2, (x - 10, y - 10, x + 11, y + 11)):
            layer.put(*p, FELT(min(1.0, luma(plain.rgb(*p)) / 150)))
        return
    head = bare if hat_off else (turned((x, y), -2, 5, angle), angle)
    if key.startswith("5."):        # he is thrown back and the hat flies off: the ear goes with the face, if it shows
        head = face and ((sum(p[0] for p in face) / len(face) - 5, sum(p[1] for p in face) / len(face) - 1), 0)
    hat = {}
    for p in pixels(plain, lambda r, g, b: not (r > g * 1.25 and r > 46) and g < 150 + b, (x - 24, y - 24, x + 25, y + 25)):
        i, j = turned((0, 0), p[0] - x, p[1] - y, -angle)
        if abs(i) < (11 if j > -5 else 9) and -16 < j < 3:
            hat[p] = i, j
    cloth = {(round(i), round(j)): luma(plain.rgb(*p)) for p, (i, j) in hat.items() if abs(i) < 8 and j < -3}
    if not cloth:
        return
    middle = sorted(cloth.values())[len(cloth) // 2]
    for p in hat:
        layer.erase(*p)
    free_of_him = lambda p: p in hat or p in gone or not plain.solid(*p)
    x, y = turned((x, y), 0, -3, angle)

    def clear_of_skin(p):
        r, g, b = plain.rgb(*p)
        return not (r > 120 and r > g * 1.12 and g > b)

    body = grown([(1, 1), (2, -7), (-4, -13), (-13, -10), (-15, 1), (-14, 15)], lambda t: 6.2 * (1 - t) ** 1.1 + 1.6, (x, y), angle)
    torn = grown([(-14, 5), (-18, 10), (-19, 17)], lambda t: 1.9 * (1 - t) + 0.6, (x, y), angle, least=0.4)
    cap = {p: (0.6 + 0.4 * t, a) for p, (t, a) in torn.items()}
    cap.update(body)
    # the hanging end lies on his coat, the crown stays behind his hand or boot
    cap = {p: v for p, v in cap.items() if free_of_him(p) or (v[0] > 0.45 and clear_of_skin(p))}
    light = {}
    for p, (t, across) in cap.items():
        own = cloth.get((round(across * 6), round(-4 - 8 * min(t, 1))), middle) / max(middle, 1)
        lit = 0.64 - 0.4 * abs(across - 0.3) ** 1.3
        crease = 0.22 * (0.27 < t < 0.37 and across < 0.4) + 0.2 * (0.5 < t < 0.57) + 0.16 * (0.74 < t < 0.8)
        wet = 0.2 * (t > 0.72 and noise((p[0] - x) // 2, (p[1] - y) // 2, "blood") < 0.45)
        light[p] = lit * (0.6 + 0.4 * min(1.5, own)) - crease - wet + 0.09 * (noise(p[0] - x, p[1] - y, "felt") - 0.5)
    for (px, py), v in light.items():
        free = lambda i, j: (px + i, py + j) not in cap
        v = 0.04 if free(0, 1) or free(-1, 0) else v + 0.12 if free(0, -1) or free(1, 0) else v
        layer.put(px, py, FELT(max(0.0, min(1.0, v))))
    # a soaked band round his brow in place of a rim, with an uneven lower edge
    band = grown([(-7.5, -0.5), (0, 0.8), (8, -0.5)], lambda t: 2.1, turned((x, y), 0, 1, angle), angle)
    ragged = lambda i, j: j > 2.5 and noise(round(i), 7, "edge") < 0.3
    for p, (t, across) in band.items():
        i, j = turned((0, 0), p[0] - x, p[1] - y, -angle)
        if ragged(i, j) or not free_of_him(p) and not clear_of_skin(p):    # over his hair and brow, behind his hand
            continue
        layer.put(*p, FELT(0.08 if across > 0.3 else 0.3 + 0.2 * (t - 0.5) + 0.3 * (noise(p[0] - x, p[1] - y, "rim") - 0.5)))
    for i, j, v in ((5, 4, 0.55), (5, 5, 0.4), (-14, 17, 0.5), (-14, 18, 0.6)):      # drops
        px, py = turned((x, y), i, j, angle)
        layer.put(round(px), round(py), FELT(v))
    if head:
        pointed_ear(layer, *head)
    for i, colour in ((3, (18, 22, 16)), (4, (244, 206, 70)), (5, (18, 22, 16))):       # a yellow eye
        p = tuple(round(v) for v in turned((x, y), i, 8, angle))
        if p in face and not key.startswith("5."):
            layer.put(*p, colour)


# -------------------------------------------------------------------------------------- Dusk stag
DUSK = ramp((10, 8, 14), (38, 28, 46), (74, 54, 76), (126, 88, 104), (196, 146, 132))
HORN = ramp((16, 12, 12), (84, 68, 58), (162, 142, 118), (228, 214, 186))
MANE = ramp((8, 6, 10), (26, 18, 26), (52, 36, 44), (92, 64, 66), (150, 108, 96))


@functools.lru_cache(maxsize=None)
def pelt():
    """Light and dark of the mane of the Scorpicore, tile of 22 x 30 pixels."""
    im = pieces.pose("cmcore.def", 2, 0)
    return {(i, j): luma(im.getpixel((223 + i, 212 + j))) / 110 for i in range(16) for j in range(32)}


# where his antlers have the colour of his coat
GILT = {"3.1": ((160, 130, 250, 176), (160, 130, 204, 184)), "3.2": ((160, 130, 250, 181), (160, 130, 196, 192)), "3.3": ((160, 130, 250, 184), (160, 130, 204, 197)),
        "5.3": ((190, 130, 260, 180), (233, 130, 260, 194)), "5.4": ((190, 150, 234, 190),), "5.5": ((210, 190, 232, 212),)}


def stag(key, layer, plain, ctx):
    """The mane of a stag in the rut: long dark fur down his neck and under his throat."""
    coat(layer, plain, lambda p: plain.rgb(*p)[2] > plain.rgb(*p)[1] * 1.02 or any(x0 <= p[0] < x1 and y0 <= p[1] < y1 for x0, y0, x1, y1 in GILT.get(key, ())))
    x, y, _, view, *rest = ctx.at
    mane(layer, x, y, *rest)


def coat(layer, plain, horn):
    """Repaints him all over. horn(place): whether it is a part of the antlers."""
    for p in pixels(plain, lambda r, g, b: True):
        t = luma(plain.rgb(*p)) / 255
        layer.put(*p, HORN(min(1.0, t * 1.5)) if horn(p) else DUSK(min(1.0, t * 1.1)))


def mane(layer, x, y, wx, wy, jx, jy, cx, cy, size=1.0, rows=11, locks=8):
    """Locks of fur between the poll x, y, the withers w, the jaw j and the chest c."""
    along = math.atan2((wy + cy) / 2 - (y + jy) / 2, (wx + cx) / 2 - (x + jx) / 2)      # down the neck
    for n in range(rows):                   # from the chest up, so that the upper locks lie over the lower ones
        t = 1 - n / (rows - 1)
        (ax, ay), (bx, by) = (x + (wx - x) * t, y + (wy - y) * t), (jx + (cx - jx) * t, jy + (cy - jy) * t)
        for k in range(locks):
            a = (k + 0.5 * (n % 2)) / (locks - 1)
            if a > 1:
                continue
            grain = noise(n, k, "lock")
            root = ax + (bx - ax) * a + grain - 0.5, ay + (by - ay) * a
            long = (5 + 2.5 * t + 2 * a + 3 * grain) * size
            turn = along + (math.pi / 2 - along) * (0.35 + 0.4 * a) + 0.5 * (grain - 0.5) + (0.35 - 0.35 * a)
            lock = grown([(0, -1), (long * 0.5 * math.cos(turn + 0.3), long * 0.5 * math.sin(turn + 0.3)), (long * math.cos(turn), long * math.sin(turn))],
                         lambda s: (2.0 * (1 - s) ** 0.7 + 0.5) * size, root, 0, 0.45, 9)
            for p, (s, across) in lock.items():
                own = pelt().get((round(8 + across * 2 + k * 2) % 16, round(s * long + n * 3) % 32), 1)
                v = (0.34 + 0.3 * grain) * (0.5 + 0.5 * own) + 0.22 * (1 - abs(across)) - 0.2 * s + 0.2 * (a - 0.4) - 0.1 * t
                v *= 1 if (p[0], p[1] + 1) in lock else 0.62
                layer.put(*p, MANE(max(0.0, min(1.0, v))))


# ------------------------------------------------------------------------------------ Storm sylph
@functools.lru_cache(maxsize=None)
def spark(number):
    """The arcs of a Titan's lightning where it strikes."""
    im = pieces.pose("cprgtix.def", 0, number)
    box = im.getbbox()
    im = pieces.cut(im, box, lambda x, y, c: luma(c) > 60 and y < 62)
    lit = {(i, j) for i in range(im.width) for j in range(im.height) if im.getpixel((i, j))[3]}
    thick = {(i, j) for i, j in lit if {(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} <= lit}
    for p in lit:           # without the bolt itself, only the arcs round it
        if min(im.getpixel(p)[:3]) > 240 or any((p[0] + a, p[1] + b) in thick for a in (-1, 0, 1) for b in (-1, 0, 1)):
            im.putpixel(p, (0, 0, 0, 0))
    return im, (im.width / 2, im.height / 2)


STORM = ramp((6, 7, 14), (26, 29, 42), (46, 51, 68), (66, 74, 96), (92, 108, 136), (150, 204, 236), (232, 250, 255))
PALE = ramp((10, 12, 24), (48, 56, 80), (98, 112, 142), (148, 166, 192), (192, 208, 226), (246, 251, 255))


def sylph(key, layer, plain, ctx):
    """A dark cloud round her, and lightning that runs over it. view "w": she flies, the cloud trails behind her."""
    x, y, angle, view = ctx.at
    group, number = place(key)
    for p in pixels(plain, lambda r, g, b: True):
        r, g, b = plain.rgb(*p)
        i, j = turned((0, 0), p[0] - x, p[1] - y, -angle)
        t = luma((r, g, b)) / 255
        if b > r * 1.12:
            continue
        cloud = p[1] > y + 28 and p[0] < x + 3 if view == "w" else j > 31 and abs(i) < 19
        layer.put(*p, (STORM if cloud and view != "h" else PALE)(t))
    n = group * 3 + number
    if view == "h":
        return
    for (dx, dy), size, step in SPARKS:
        im, pivot = spark((n * 3 + step) % (7 if ctx.small else 8))
        at = (x - 18, y + 41) if view == "w" else turned((x, y), dx + 3 * noise(n, step) - 1.5, dy, angle)
        layer.stamp(im, size, angle + 90 * ((n + step) % 4), pivot, at, cover=0.28, shade=False)


SPARKS = (((3, 52), 0.7, 2),)


# ------------------------------------------------------------------------------------- Thorn seer
@functools.lru_cache(maxsize=None)
def twig():
    """The bare branches on the head of a Dendroid."""
    im = pieces.cut(pieces.pose("ctree.def", 2, 0), (173, 160, 195, 180), lambda x, y, c: c[1] < c[0] * 1.1 and not (y > 174 and x < 186))
    return pieces.whole(im), (19, 17)


PLUM = "13.4", "13.5", "5.3", "5.4", "5.5"
EMERALD = ramp((8, 14, 12), (18, 52, 40), (38, 100, 74), (66, 148, 106), (122, 194, 150), (222, 240, 214))


def golden(c):
    h, s, v = hue_of(c)
    return 28 <= h < 62 and s >= 0.5 and (v <= 0.75 or s >= 0.65)      # a lit fingertip is paler than the gold


def umber(c):
    """The satin in deep shade, and also the shaded side of skin."""
    h, s, v = hue_of(c)
    return 20 <= h < 28 and s >= 0.6


def glinting(c):
    """A light on the satin: pale yellow to almost white."""
    h, s, v = hue_of(c)
    return 20 <= h < 70 and s >= 0.05 and v > 0.7


def gown(plain, box, held):
    """The pixels of the golden dress inside box. held(p): p belongs to the lyre she holds."""
    def found(rule, within):
        return {p for p in pixels(plain, lambda *c: rule(c), within) if not held(p)}
    # the shaded side of a hand is as yellow as the gold, but only in specks
    dress = set().union(*(part for part in parts_of(found(golden, box)) if len(part) >= 30))
    light, shade = found(glinting, box), found(umber, box)
    for _ in range(8):       # the middle of a broad highlight is several rings away from the gold
        # yellow lights count next to the gold; white ones only inside it, or the sleeve would turn green too
        dress |= {p for p in (light | shade) - dress for near in [sum(q in dress for q in around(p))]
                  if near >= 5 or near >= 4 and plain.rgb(*p)[2] < plain.rgb(*p)[1] * 0.84
                  or near >= 3 and p in shade}
    if box:             # with her arms spread the neckline is higher; only strong gold is dress there, not hair
        top = box[1]
        neck = found(lambda c: golden(c) and hue_of(c)[1] >= 0.7 or umber(c), (box[0], top - 4, box[2], top))
        for _ in range(4):
            dress |= {p for p in neck - dress if any(q in dress for q in around(p))}
    # an odd colour with the dress all around it is a fold too
    dress |= {p for p in found(lambda c: True, box) - dress if sum(q in dress for q in around(p)) >= 7}
    return dress


def seer(key, layer, plain, ctx):
    """A green dress and a crown of bare thorny branches."""
    x, y, angle, view = ctx.at
    lies = view == "h"
    # the palette repaint cannot tell the dress from the lyre and the sleeve: every other pixel goes back
    for p in pixels(plain, lambda *c: True):
        if layer.rgb(*p) != plain.rgb(*p):
            layer.put(*p, plain.rgb(*p))
    box = None if lies else (0, y + 10, plain.w, plain.h)
    # the lyre reaches further in above the neckline, where she holds it while turning
    for p in gown(plain, box, lambda p: not lies and p[1] < y + 26 and p[0] > x + (8 if p[1] >= y + 10 else 5)):
        layer.put(*p, EMERALD(min(1.0, luma(plain.rgb(*p)) / 235)))
    if key in PLUM:             # the town's picture has the dress of the unit before the upgrade here
        for p in pixels(plain, lambda r, g, b: True, (0, 0 if lies else y + 12, plain.w if lies else x + 12, plain.h)):
            r, g, b = plain.rgb(*p)
            if max(r, g, b) < 62 or r > g * 1.55 and r < 215 or not lies and (r > g * 1.3 and b > g * 0.9 and r < 130 or p[1] > y + 36 and r > b * 1.1 and r > g):
                layer.put(*p, EMERALD(min(1.0, (luma((r, g, b)) + 14) / 235)))
    if lies:
        return
    im, pivot = twig()
    other = pieces.flip((im, pivot))
    if ctx.small:               # fewer and steeper, or they look like the brim of a hat
        for (head, root), dx, lean in ((other, 4, 62), ((im, pivot), -2, -48), ((im, pivot), 1, 12)):
            layer.stamp(head, 1.0, angle + lean, root, (x + dx, y - 5), behind=True, cover=0.3, tone=(18, 70, 170))
        return
    layer.stamp(other[0], 0.62, angle + 20, other[1], turned((x, y), 3, -5, angle), behind=True, cover=0.35, tone=(14, 44, 112))
    layer.stamp(im, 0.7, angle + 42, pivot, turned((x, y), 1, -5, angle), behind=True, cover=0.35, tone=(18, 56, 140))
    layer.stamp(im, 0.8, angle - 4, pivot, turned((x, y), -4, -3, angle), behind=True, cover=0.35, tone=(18, 60, 150))


# ------------------------------------------------------------------------------------ Thorn queen
BLACK = ramp((18, 17, 24), (52, 50, 62), (88, 86, 102), (124, 122, 138))
THORN = ramp((8, 7, 10), (38, 33, 38), (84, 74, 80), (150, 136, 134))
CRIMSON = ramp((10, 3, 7), (46, 8, 18), (88, 16, 28), (132, 30, 40), (186, 78, 76))
CREST = ((226, 207), (229, 202), (233, 198), (238, 196))       # on the standing horse, whose head is at 240, 203


def queen(key, layer, plain, ctx):
    """A crimson dress, and long thorns along the crest of her horse."""
    x, y, angle, view, *horse = ctx.at
    dress, painted = TURNED.get(key, DRESS), set()
    for p in pixels(plain, lambda r, g, b: True, (x - 30, y - 16, x + 32, y + 62)):
        i, j = turned((0, 0), p[0] - x, p[1] - y, -angle)
        r, g, b = plain.rgb(*p)
        if view == "d" and not (-9 < i < 9 and -14 < j < 9):
            i, j = p[0] - x, p[1] - y
        if -9 < i < 9 and -14 < j < 9:
            layer.put(*p, (r, g, b))
        elif max(r, g, b) - min(r, g, b) < 46 and any(inside(i, j, piece) for piece in dress):
            layer.put(*p, CRIMSON(luma((r, g, b)) / 255))
            painted.add(p)
    group, number = place(key)
    light = group in (11, 12, 13, 17) and number        # the light of her spell stays white: there only the legs can be told from it
    for p in pixels(plain, lambda r, g, b: max(r, g, b) - min(r, g, b) < 50 and min(r, g, b) > 150, (0, 0, plain.w, plain.h)):
        if p in painted or abs(p[0] - x) < 10 and abs(p[1] - y) < 15:
            continue
        if not light or p[1] > y + 56 and p[0] < x + (-18 if group == 13 else 44):
            layer.put(*p, BLACK((luma(plain.rgb(*p)) - 60) / 195))
    thorns(layer, (x, y), angle, horse, view != "h")


def thorns(layer, at, angle, horse=(), crown=True):
    """The crown, and the crest of the horse whose head is at `horse`: x, y and the degrees it is turned by."""
    im, pivot = spike()
    for lean, dx, size in ((-52, -6, 0.5), (48, 5, 0.5), (-28, -4, 0.62), (24, 3, 0.62), (-2, -1, 0.72)) if crown else ():
        layer.stamp(im, size, angle + lean + 30, pivot, turned(at, dx, -6, angle), cover=0.4, tone=(14, 40, 120))
    if not horse:
        return
    hx, hy, turn = (*horse, 0)[:3]
    for n, (cx, cy) in enumerate(CREST):
        root = turned((hx, hy), cx - 240, cy - 203, turn)
        layer.stamp(im, (0.62, 0.74, 0.74, 0.62)[n], turn + (-34, -26, -18, -4)[n], pivot, root, cover=0.35, tone=(22, 62, 176))


DRESS = (((-5, 20), (6, 20), (10, 29), (16, 33), (18, 40), (9, 49), (6, 56), (-4, 56), (-4, 45), (-3, 35)),
         ((-9, 5), (-4, 12), (-8, 25), (-19, 27), (-15, 14)), ((4, 8), (10, 9), (15, 18), (10, 21)))


# the same where she is not seen from the side
TURNED = {"3.1": (((2, 10), (12, 8), (13, 24), (11, 38), (3, 38), (3, 22)),),
          "3.2": (((10, 4), (22, 4), (30, 25), (14, 30), (12, 14)),),
          "5.3": (((-16, 1), (-9, 1), (-10, 14), (-15, 14)), ((-9, 4), (5, 4), (6, 14), (-6, 14))),
          "5.4": (((-10, 8), (4, 8), (6, 14), (2, 36), (-14, 40), (-16, 20)), ((8, -6), (22, -6), (20, 0), (12, 11), (8, 8))),
          "7.1": (((-8, 8), (-3, 14), (-12, 28), (-28, 32), (-26, 26)), ((-9, 22), (2, 22), (1, 34), (-3, 48), (-10, 56), (-16, 56), (-10, 36))),
          "7.2": (((-8, 11), (-4, 16), (-14, 26), (-26, 30), (-24, 22)), ((9, 11), (27, 24), (26, 30), (18, 28), (8, 18)),
                  ((-8, 28), (-2, 28), (-3, 52), (-9, 56), (-10, 40)), ((9, 28), (15, 30), (20, 52), (13, 52), (9, 40)))}


def inside(x, y, outline):
    hit = False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


# --------------------------------------------------------------------------------------- Hesperid
@functools.lru_cache(maxsize=None)
def bird_wing():
    """The raised far wing of the Firebird."""
    im = pieces.pose("cfbird.def", 0, 0)
    return pieces.cut(im, (244, 143, 313, 200), lambda x, y, c: x > 244 and (x < 262 and y < 190 + (x - 244) * 0.1 or y < 190 - (x - 262) * 0.15)), (10, 46)


PEACH = ramp((30, 14, 24), (108, 52, 62), (186, 104, 92), (232, 166, 126), (250, 224, 184))
SUNSET = ramp((34, 12, 14), (112, 40, 22), (186, 84, 34), (232, 140, 66), (250, 204, 142))
VIOLET = ramp((18, 10, 32), (58, 32, 80), (104, 62, 126), (158, 104, 156), (222, 176, 196))


def aurora(key, layer, plain, ctx):
    """The colours of the sky after sunset, and the wings of a Firebird."""
    x, y, angle, view = ctx.at
    for p in pixels(plain, lambda r, g, b: b > r * 0.86, (x - 60, y - 40, x + 60, y + 106)):
        c = plain.rgb(*p)
        if not ctx.small and min(c) > 249 or place(key)[0] in (11, 12, 13) and (      # her spell
                p[0] > x + 18 and (p[1] < y + 60 or max(c) - min(c) > max(c) * 0.45) or p[0] > x + 24 or p[0] > x + 6 and p[1] < y - 9
                or p[0] > x + 7 and p[1] < y + 30 and c[2] > c[0] * 1.25):
            continue
        t = luma(c) / 255
        down = max(0.0, min(1.0, (p[1] - y - 34) / 50))
        glow = 0.55 * (1 - down) if min(c) > 240 else 0          # white is the light she makes, one flat colour: it stays the brightest
        layer.put(*p, [(a + (b - a) * down) * (1 - glow) + top * glow for a, b, top in zip(PEACH(t * 0.92), VIOLET(t * 0.92), (255, 246, 222))])
    im, pivot = bird_wing()
    left = pieces.flip((im, pivot))
    far, near = (0.85, 0.85) if view == "f" else (0.72, 0.9)
    right_angle = -6 if view == "f" else -14
    wings = layer.stamp(im, far, angle + right_angle, pivot, (x + 3, y + 22), behind=True, cover=0.4, tone=[v * 0.85 for v in EMBER])
    wings.update(layer.stamp(left[0], near, angle + 6, left[1], (x - 6, y + 24), behind=True, cover=0.4, tone=EMBER))
    for p in wings:                     # they scatter with her own
        if random.Random(f"{p}").random() > SOLID.get(key, 1) and not plain.solid(*p):
            layer.new.pop(p, None)


SOLID = {"3.2": 0.45, "3.3": 0.45, "3.4": 0.5, "3.5": 0.7, "5.1": 0.35, "20.2": 0.7, "20.3": 0.25}

EMBER = (22, 80, 160)


UNITS = {"ftNightFae": fae, "ftRedCap": redcap, "ftDuskStag": stag, "ftStormSylph": sylph, "ftThornSeer": seer, "ftThornQueen": queen,
         "ftDuskAurora": aurora}


# ------------------------------------------------------------------------------- hero specialties
# the heroes of the game whose specialty pictures two Fairy heroes take: Luna (Fire Wall), Caitlin (gold)
SPECIALTY_OF = {"fireWall": 136, "gold": 15}


def specialties(h3sprite):
    """{path in the mod: picture} of the new specialties of Sarisa and Arina. h3sprite: the game's H3sprite.lod."""
    files = {}
    for size, side in (("large", 44), ("small", 32)):
        sprite = defio.read_def(lod.read(f"un{side}.def", h3sprite))
        frames = sprite["groups"][0][1]
        for name, hero in SPECIALTY_OF.items():
            width, height, pixels = sprite["frames"][frames[hero][1]]
            image = Image.new("RGB", (width, height))
            image.putdata([sprite["palette"][i] for i in pixels])
            out = io.BytesIO()
            image.save(out, "PNG")
            files[f"sprites/balans/fairy/specialty/{name}-{size}.png"] = out.getvalue()
    return files
