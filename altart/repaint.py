"""Units of Preserve made only of their own pixels: no part of another picture.

A figure is repainted by region, with the light and dark it already has, and new shapes grow out of its own outline.
gnome(): his hair becomes a felt cap whose end hangs down behind, his coat is of the same cloth.
coat() and fangs(): the coat of a wild tiger and the two long fangs of a sabretooth. All of them draw the battle frames,
the map figure and the portrait."""
import math

from PIL import Image

from . import engine, portraits
from .engine import luma, noise
from .portraits import MASK
from .portraits2 import area
from .portraits4 import start
from .units import ramp
from .wilds import parts_of, turned

# How many palette entries the new colours need: much of the figure is painted anew
SLOTS = {"sabretooth": 224, "gnomeSlinger": 112}

FELT = ramp((16, 8, 8), (78, 24, 20), (138, 46, 34), (196, 92, 66))
SNOW = ramp((34, 32, 34), (110, 108, 108), (176, 174, 172), (236, 234, 230))
CREAM = ramp((14, 14, 12), (84, 78, 66), (168, 156, 134), (238, 230, 210))
RUST = ramp((14, 10, 8), (92, 48, 20), (190, 104, 42), (246, 178, 96))
DEEP = ramp((12, 8, 8), (72, 30, 14), (150, 70, 28), (222, 136, 66))
BONE = ramp((34, 22, 14), (104, 78, 50), (190, 162, 116), (240, 226, 190), (255, 250, 232))


def mix(a, b, t):
    return [p + (q - p) * t for p, q in zip(a, b)]


def step(v, low, high):
    t = max(0.0, min(1.0, (v - low) / (high - low)))
    return t * t * (3 - 2 * t)


def body(plain):
    return {(x, y) for y in range(plain.h) for x in range(plain.w) if plain.solid(x, y)}


# --------------------------------------------------------------------------------------- tiger
def fang(root, long, wide, lean, bend=0.1, least=0.42):
    """Pixels of a fang below `root` as {(x, y): (along, across, share)}: along from 0 at the gum to 1 at the tip, across from -1
    on the left to 1, and how much of the pixel it fills, `least` or more. lean: degrees by which it points back, to the left;
    bend: how far the tip curls back, in lengths."""
    a = math.radians(lean)
    down, side = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
    hits = {}
    reach = int(long + wide + 3)
    fine = 4
    for y in range(round(root[1]), int(root[1]) + reach):       # the lip cuts it off level
        for x in range(int(root[0]) - reach, int(root[0]) + reach):
            for j in range(fine):
                for i in range(fine):
                    dx, dy = x + (i + 0.5) / fine - 0.5 - root[0], y + (j + 0.5) / fine - 0.5 - root[1]
                    t = (dx * down[0] + dy * down[1]) / long
                    if not -0.2 <= t <= 1:
                        continue
                    c = dx * side[0] + dy * side[1] + bend * long * t * t
                    r = wide / 2 * (1 - max(0, t) ** 2.2) + 0.3
                    if abs(c) <= r:
                        n, p, q = hits.get((x, y), (0, 0, 0))
                        hits[x, y] = n + 1, p + t, q + c / r
    return {p: (t / n, c / n, n / fine ** 2) for p, (n, t, c) in hits.items() if n >= fine * fine * least}


def bone(shape, x, y, dim=1.0):
    """Lit from the upper right as the rest: a dark edge on the left, light along the right side, yellower at the gum."""
    t, c, _ = shape[x, y]
    left, right = (x - 1, y) in shape, (x + 1, y) in shape
    v = 0.66 + 0.2 * c - 0.2 * (1 - t) ** 2 + 0.08 * t
    if not left and right:
        v = 0.34 if (x + 2, y) in shape else 0.46
    elif not left:
        v = 0.7
    if t < 0.12:                                # the shadow of the lip
        v *= 0.72
    return BONE(max(0.0, min(1.0, v * dim)))


def fangs(layer, plain, figure, at, s=1.0, small=False):
    """The far fang stands a little further along the lip, behind the near one and the lower jaw."""
    x, y, _, view, fx, fy, lean = at
    long, wide = (11 * s, 3.3 * s) if not small else (8.2, 2.3)
    root = x + fx, y + fy + 0.5
    inside = lambda p: p in figure and not (c := plain.rgb(*p))[0] > c[1] * 1.35
    if view == "f":
        for sign in (-1, 1):
            tooth = fang((x + sign * fx, root[1]), long * 0.86, wide * 0.95, 0, 0.04 * sign)
            press(layer, tooth)
            for p in tooth:
                layer.put(*p, bone(tooth, *p))
        return
    a = math.radians(lean)
    gap = 4.3 if not small else 3
    far = fang((root[0] + gap * s * math.cos(a), root[1] + gap * s * math.sin(a) * 0.8), long * 0.88, wide * 0.78, lean)
    near = fang(root, long, wide, lean)
    for p in whole(p for p in far if not inside(p) and p not in near):
        layer.put(*p, bone(far, *p, 0.8))
    for x, y in near:                           # the dark of the mouth between the two
        p = x + 1, y
        if p not in near and (x + 2, y) in far and not inside(p):
            layer.put(*p, BONE(0.02))
    if view == "b":                             # seen from behind, the cheek hides the gum
        near = {p: near[p] for p in whole(p for p in near if not inside(p))}
    else:
        press(layer, near)
    for p in near:
        layer.put(*p, bone(near, *p))


def whole(points):
    """The largest connected part: a tip that shows on the other side of the jaw is left out."""
    return (parts_of(points) or [set()])[0]


def press(layer, tooth):
    """The shadow of the fang on the jaw behind it."""
    for x, y in tooth:
        for p, k in (((x - 1, y), 0.45), ((x - 2, y), 0.75), ((x, y + 1), 0.5)):
            if p not in tooth and (x - 1, y) not in tooth and (c := layer.rgb(*p)):
                layer.put(*p, [v * k for v in c])


def coat(layer, plain, figure, at, s=1.0):
    """The coat of a wild tiger: dark back, pale muzzle, belly and legs."""
    x0, y0, angle = at[:3]
    top, across, tall = {}, {}, {}
    for x, y in figure:
        top[x] = min(top.get(x, y), y)
    for lines, turn in ((across, lambda a, b: (b, a)), (tall, lambda a, b: (a, b))):        # width of the part at each pixel
        for a in range(plain.w if lines is tall else plain.h):
            run = []
            for b in range((plain.h if lines is tall else plain.w) + 1):
                if turn(a, b) in figure:
                    run.append(b)
                elif run:
                    lines.update((turn(a, c), len(run)) for c in run)
                    run = []

    def where(x, y):
        i, j = turned((0, 0), x - x0, y - y0, -angle)
        return i / s, j / s
    thin = parts_of(p for p in figure if where(*p)[0] < -45 and min(across[p], tall[p]) < 6 * s)
    tail = next((part for part in thin if min(figure) in part), ())     # it reaches furthest to the left
    ground = max(y for x, y in figure if (x, y) not in tail)
    for x, y in figure:
        c = plain.rgb(x, y)
        (i, j), down = where(x, y), (y - top[x]) / s
        if c[0] > c[1] * 1.35 and c[0] > 40 and -8 < i < 14 and j < 17:      # the open mouth
            layer.put(x, y, c)
            continue
        light, n = min(1.0, luma(c) / 236), noise(x // 2, y // 2, 7) - 0.5
        wide = min(across[x, y], tall[x, y]) if i > 4 else across[x, y]     # a paw stretched out forwards lies flat
        limb = (1 - step(wide / s, 11, 19)) * ((x, y) not in tail) * (i < 4 or j > 13)
        leg = limb * max(step(down, 14, 26), step(y, ground - 20 * s, ground - 9 * s) if s == 1 else 0)
        chin = step(j + n * 3, 3.5, 8) * step(i + n * 3, -9, -4) * (1 - step(j, 13, 17))
        belly = 0.8 * step(down + n * 4, 17, 27)
        colour = mix(mix(DEEP(light), RUST(light), step(down + n * 4, 1, 12)), CREAM(light), max(leg, chin, belly))
        layer.put(x, y, colour)


def sabretooth(key, layer, plain, ctx):
    """Two long fangs under the upper lip, and a coat of its own."""
    figure = body(plain)
    at = ctx.at if len(ctx.at) > 4 else (*ctx.at, 5, 6, 10)     # the map figure
    coat(layer, plain, figure, at)
    fangs(layer, plain, figure, at, small=ctx.small)


# --------------------------------------------------------------------------------------- gnome
def grey(c):
    return max(c) - min(c) < 26 and c[0] <= c[2] + 16


def pink(c):
    return c[0] > c[1] * 1.14 and c[0] > c[2] * 1.08 and luma(c) > 105 and c[2] > c[1] * 0.78


def gnome(layer, plain, at, s=1.0, masks=None):
    """at: middle of the head and its angle. masks: hair, beard and coat of the portrait, where he looks at the viewer."""
    x0, y0, angle = at[:3]
    figure, hair, beard, vest = body(plain), set(), set(), set()

    def where(x, y):
        i, j = turned((0, 0), x - x0, y - y0, -angle)
        return i / s, j / s
    for x, y in figure:
        c = plain.rgb(x, y)
        i, j = where(x, y)
        if masks:
            if masks[0].getpixel((x, y)) > 127:
                hair.add((x, y))
            elif masks[1].getpixel((x, y)) > 127 and not pink(c):
                beard.add((x, y))
            elif masks[2].getpixel((x, y)) > 127 and not pink(c) and c[0] > c[2] * 1.25:
                vest.add((x, y))
        elif pink(c) and j > -5:
            continue
        elif -9 <= i <= 10 and -10 <= j <= 0 and (i < 4 or j < -3) or -9 <= i <= -1 and 0 < j <= 6:
            hair.add((x, y))
        elif -2 <= i <= 11 and 0 < j <= 16 and grey(c) and (i > 1 or j > 8):
            beard.add((x, y))
        elif -12 <= i <= 9 and 5 <= j <= 32 and c[0] > c[2] * 1.35 and luma(c) < 190:
            vest.add((x, y))
    bright = {}
    for part, colours, gain in ((hair, FELT, 1.0), (vest, FELT, 0.92), (beard, SNOW, 1.0)):
        ordered = sorted(luma(plain.rgb(*p)) for p in part) or [1]
        most = max(1, ordered[int(len(ordered) * 0.97)])
        for p in part:
            bright[p] = luma(plain.rgb(*p)) / most
            layer.put(*p, colours(max(0.0, min(1.0, bright[p] * gain))))
    for x, y in hair:                           # the rim, turned up over the brow
        low = next((k for k in range(1, 9) if (x, y + k) not in hair), 9) / s
        if (masks or where(x, y)[0] > -3) and low <= 2.6:
            layer.put(x, y, FELT(max(0.0, min(1.0, 0.5 + bright[x, y] * 0.42 if low < 2.2 else 0.16))))
    end = {}
    for t in range(15 if hair else 0):          # the end of the cap narrows on its way back and down
        u = t / 14
        w = math.sin(u * math.pi / 2)
        cx, cy, r = (4.3 + 4.3 * w, -3.4 + 11 * u ** 1.1, 3.2 * (1 - u) ** 0.6 + 0.7) if masks else (-5 - 6.5 * w, -4.5 + 15 * u ** 1.25, 4.9 * (1 - u) ** 0.6 + 0.9)
        for n in range(21):                     # upright strokes, only their upper ends spread
            j = n / 2 - 5
            for i in (k / 2 ** (n + 1) for k in range(-10, 11)):
                if math.hypot(i, j) <= r and (p := turned((x0, y0), (cx + i) * s, (cy + j) * s, angle)) not in hair:
                    end[p] = max(end.get(p, -9), (i * 0.5 - j * 0.75) / max(r, 1) * 0.32 + 0.46 - 0.12 * u)
    hidden = lambda p: p in figure and p not in vest and not grey(plain.rgb(*p)) and (masks or p[0] > x0 - 4)
    end = {p: v for p, v in end.items() if not hidden(p)}
    for (x, y), v in end.items():
        free = lambda i, j: (x + i, y + j) not in end and (x + i, y + j) not in hair
        v += (noise(x - x0, (y - y0) // 2, 5) - 0.5) * 0.16 + 0.05 * (free(0, -1) or free(1, 0))
        layer.put(x, y, FELT(0.1 if free(0, 1) or free(-1, 0) else max(0.0, min(1.0, v))))


def slinger(key, layer, plain, ctx):
    """A red felt cap and a coat of the same cloth."""
    gnome(layer, plain, ctx.at)


UNITS = {"sabretooth": sabretooth, "gnomeSlinger": slinger}


# ----------------------------------------------------------------------------------- portraits
def drawn(rec, draw, mirrored=False, drop=()):
    """draw(layer, plain) on the unit of the portrait; mirrored: it looks to the left; drop: scenery taken for the unit."""
    first = portraits.ORIGINAL[0].convert("RGB")
    _, figure = start(rec, drop=drop)
    unit = first.convert("RGBA")
    unit.putalpha(figure)
    if mirrored:
        unit = unit.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    layer, plain = engine.Frame(unit), engine.Frame(unit)
    draw(layer, plain)
    out = layer.result()
    if mirrored:
        out = out.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    MASK[0] = out.getchannel("A")
    first.paste(out.convert("RGB"), (0, 0), MASK[0])
    return first


def tiger_portrait(rec, figure, scenery, archive):
    """The fangs have soft edges here, as everything on a portrait."""
    picture = drawn(rec, lambda layer, plain: coat(layer, plain, body(plain), (43, 24, 0), 1.35), True)
    picture, mask = (im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for im in (picture, MASK[0]))
    near = fang((45, 33), 17, 4.6, 6, least=0.05)
    far = fang((51.2, 33), 14.5, 3.7, 6, least=0.05)
    for (x, y), (_, _, share) in near.items():  # its shadow on the jaw
        p = x - 2, y + 1
        if mask.getpixel(p):
            picture.putpixel(p, tuple(round(v * (1 - 0.45 * share)) for v in picture.getpixel(p)))
    for tooth, dim in ((far, 0.8), (near, 1.0)):
        for (x, y), (t, c, share) in tooth.items():
            # rounded: light on the right of its middle, dark at both edges
            light = 0.74 - 0.5 * abs(c - 0.25) ** 2 - 0.22 * (1 - t) ** 3 + 0.08 * t + 0.05 * (noise(x, y) - 0.5)
            colour = BONE(max(0.0, min(1.0, light * dim * (0.7 if t < 0.06 else 1))))
            picture.putpixel((x, y), tuple(round(v) for v in mix(picture.getpixel((x, y)), colour, share)))
            mask.putpixel((x, y), max(mask.getpixel((x, y)), round(255 * share)))
    MASK[0] = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def gnome_portrait(rec, figure, scenery, archive):
    hair = area([(17, 20), (17, 12), (20, 7), (25, 4), (32, 4), (38, 8), (40, 14), (39, 20), (36, 19), (34, 13), (30, 12), (22, 13), (20, 16), (20, 21)])
    beard = area([(19, 19), (22, 24), (27, 23), (33, 23), (36, 18), (37, 24), (35, 32), (31, 37), (28, 39), (24, 36), (20, 30)])
    vest = area([(8, 28), (18, 26), (24, 36), (21, 40), (22, 52), (14, 52), (12, 40)], [(37, 26), (50, 36), (46, 46), (42, 52), (33, 52), (34, 38), (36, 32)])
    scraps = [[(-1, -1), (17, -1), (17, 25), (10, 31), (-1, 31)], [(-1, 41), (12, 41), (14, 52), (11, 65), (-1, 65)],
              [(45, -1), (59, -1), (59, 14), (54, 14), (50, 23), (50, 34), (47, 32), (47, 18)], [(52, 48), (59, 44), (59, 65), (52, 65)]]
    return drawn(rec, lambda layer, plain: gnome(layer, plain, (28, 20, 0), 1.9, (hair, beard, vest)), drop=scraps)


portraits.LARGE.update(sabretooth=tiger_portrait, gnomeSlinger=gnome_portrait)
portraits.SMALL.update({name: (2, 0, 58, 56) for name in UNITS})
