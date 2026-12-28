"""The added elements of the Asylum and Preserve units."""
import functools
import math

from . import pieces
from .engine import luma, noise, parts_of
from .hota import crystals, place, quill, spike
from .more import pixels, turned
from .units import RAMPS, burn, grain, ramp, smooth


# ------------------------------------------------------------------------------------- Asylum
# the short horns of his old helmet, where the new ones do not cover them
STUBS = {"3.1": [(179, 187, 186, 193), (187, 185, 190, 187)], "3.2": [(168, 188, 179, 195)], "3.3": [(185, 185, 189, 190), (193, 185, 197, 187)],
         "3.4": [(202, 188, 206, 191), (210, 188, 213, 192)], "7.0": [(186, 187, 191, 194), (199, 186, 202, 191)],
         "7.1": [(184, 187, 190, 193), (199, 186, 202, 193)], "11.1": [(181, 186, 186, 190), (187, 184, 191, 187)],
         "11.2": [(176, 186, 183, 190), (181, 184, 185, 187)], "11.3": [(187, 186, 191, 190)], "11.4": [(189, 187, 196, 190)],
         "11.5": [(194, 186, 198, 189)], "12.4": [(210, 189, 213, 194)], "13.5": [(195, 195, 201, 203), (210, 194, 213, 201)]}


def warden(key, layer, plain, ctx):
    """Curled horns on the helmet."""
    x, y, angle, view = ctx.at
    for left, top, right, bottom in STUBS.get(key, ()):
        for i, j in pixels(plain, lambda r, g, b: luma((r, g, b)) > 55, (left, top, right + 1, bottom + 1)):
            layer.erase(i, j)
    im, pivot = pieces.ram_horn()
    if view and view in "fb":
        other = pieces.flip((im, pivot))
        layer.stamp(im, 0.6, 0, pivot, (x - 5, y - 6), cover=0.4, tone=BRONZE)
        layer.stamp(other[0], 0.6, 0, other[1], (x + 5, y - 6), cover=0.4, tone=BRONZE)
        return
    layer.stamp(im, 0.72, angle - 6, pivot, turned((x, y), -1, -5, angle), cover=0.4, tone=BRONZE)


BRONZE = (34, 84, 190)


@functools.lru_cache(maxsize=None)
def snakes():
    """The snake hair of the Medusa."""
    im = pieces.cut(pieces.pose("cmedus.def", 2, 0), (219, 179, 244, 212), lambda x, y, c: c[1] > c[0] * 1.1 and c[1] > c[2] * 1.2)
    return im, (15, 11)


RAMPS["venom"] = ramp((8, 30, 12), (22, 78, 26), (62, 138, 40), (142, 200, 78), (228, 250, 184))


def dancer(key, layer, plain, ctx):
    """The hair of a Medusa, and a whirlwind of venom."""
    blue = pixels(plain, lambda r, g, b: b > 90 and b > r * 1.35 and b > g * 1.2)
    if len(blue) > 60:
        for p in pixels(plain, lambda r, g, b: b > 60 and b > r * 1.12 and b > g * 1.04):
            layer.put(*p, RAMPS["venom"](luma(plain.rgb(*p)) / 255))
    if not ctx.at or ctx.at[3] == "h":
        return
    x, y, angle, view = ctx.at
    im, pivot = pieces.flip(snakes()) if view == "m" else snakes()
    face = {(i, j): layer.rgb(i, j) for i, j in pixels(plain, lambda r, g, b: luma((r, g, b)) > 85, (x - 5, y - 6, x + 8, y + 8))}
    smoke = pixels(plain, lambda r, g, b: luma((r, g, b)) > 48 and max(r, g, b) - min(r, g, b) < 40) if key in SMOKE else set()
    layer.stamp(im, 1.0, angle, pivot, (x, y), cover=0.45, keep=lambda i, j: (i, j) in face or (i, j) in smoke)
    for p, colour in face.items():              # the hair does not darken her face
        layer.put(*p, colour)


SMOKE = "1.3", "1.8", "1.9"        # she blows a cloud that hides her for a moment


@functools.lru_cache(maxsize=None)
def hood():
    im = pieces.cut(pieces.pose("csharp.def", 2, 0), (186, 189, 203, 210), lambda x, y, c: c[1] > c[0] * 1.15 or luma(c) < 40)
    return pieces.tinted((im, (11, 9)), (20, 108, 112), 0.9)


def hunter(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = hood()
    layer.stamp(im, 1.0, angle, pivot, (x, y), cover=0.45)


RAMPS["ghost"] = ramp((0, 24, 12), (18, 70, 42), (48, 134, 88), (128, 214, 166), (234, 255, 244))


RAMPS["sun"] = ramp((112, 34, 6), (206, 98, 14), (250, 176, 46), (255, 226, 126), (255, 252, 222))


@functools.lru_cache(maxsize=None)
def horsehair():
    """The crest of the Crusader's helmet."""
    im = pieces.cut(pieces.pose("ccrusd.def", 2, 0), (184, 178, 196, 206), lambda x, y, c: c[2] > c[0] * 1.5 or luma(c) < 30 and x < 192)
    return pieces.tinted((im, (8, 4)), (176, 22, 28), 1.0)


def crusader(key, layer, plain, ctx):
    """His sword is white-hot, his helmet has a crimson crest."""
    group, number = place(key)
    for p in pixels(plain, lambda r, g, b: b > 90 and (b > r * 1.5 and b > g * 0.98 or group == 5 and b > r * 1.12 and b > g * 1.04)):
        layer.put(*p, RAMPS["sun"](luma(plain.rgb(*p)) / 300))
    for blade in parts_of(pixels(plain, lambda r, g, b: b > r + 22 and b > 130)):
        if len(blade) < 45:
            break
        for p in blade:
            r, g, b = plain.rgb(*p)
            layer.put(*p, RAMPS["sun"](max(0.0, min(1.0, (luma((r, g, b)) - 108) / 165))))
        if len(blade) < 900 and group != 5:
            edge = [p for p in blade if (p[0], p[1] - 1) not in blade]
            burn(layer, edge, 5, group * 7 + number, "sun", sway=2.0, fine=2.4, gap=0.2, behind=plain.solid)
    if ctx.at and ctx.at[3] != "h":
        x, y, angle, view = ctx.at
        im, pivot = horsehair()
        layer.stamp(im, 1.0, angle + 10, pivot, turned((x, y), -4, -11, angle), cover=0.45, tone=(26, 60, 130))


def mare(key, layer, plain, ctx):
    """Her mane, tail and fetlocks burn, dark red at the skin and bright outside, and light the skin next to them."""
    group, number = place(key)
    for x, y in () if ctx.small else pixels(plain, lambda r, g, b: b > g * 1.08 and b > r * 0.98 and b > 70):      # the sparks of her spell
        layer.put(x, y, RAMPS["fire"](0.12 + 0.88 * (luma(plain.rgb(x, y)) / 235) ** 1.6))
    hair = pixels(plain, (lambda r, g, b: r > g * 1.25 and b > g * 1.2 and r > 45) if ctx.small else lambda r, g, b: r > g * 1.7 and r > b * 1.05 and r > 60)
    if ctx.small:       # without her eye
        hair = {p for lock in parts_of(hair) if len(lock) > 8 for p in lock}
    if not hair:
        return
    tones = sorted(luma(plain.rgb(*p)) for p in hair)
    low, high = tones[len(tones) // 20], tones[-len(tones) // 20 - 1]
    skin = lambda x, y: plain.solid(x, y) and (x, y) not in hair
    depth, edge = {}, {p for p in hair if any(skin(p[0] + i, p[1] + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for step in range(7):           # how far each pixel of the mane is from the skin
        depth.update((p, step) for p in edge)
        edge = {q for p in edge for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (q := (p[0] + i, p[1] + j)) in hair and q not in depth}
    for p in hair:
        t = max(0.0, min(1.0, (luma(plain.rgb(*p)) - low) / (high - low + 1)))
        if ctx.small:           # the map figure has no strands of its own
            t = 0.15 * t + 0.95 * smooth((p[0] + 0.6 * p[1]) / 2.6, (p[1] - 0.4 * p[0] + 2 * number) / 6, 0, "mane")
        layer.put(*p, RAMPS["ember"](min(1.0, 0.1 + (0.35 + 0.6 * t) * (0.55 + 0.075 * depth.get(p, 7)))))
    burn(layer, {p for p in hair if not plain.solid(p[0], p[1] - 1)}, 3.4 if ctx.small else 5, group * 7 + number, "ember", wind=-0.7, sway=2.2,
         fine=4 if ctx.small else 2.4, gap=0.2, glow=0.72, behind=plain.solid)
    for x, y in pixels(plain, lambda r, g, b: True, (min(x for x, _ in hair) - 4, min(y for _, y in hair) - 4, max(x for x, _ in hair) + 5, max(y for _, y in hair) + 5)):
        if (x, y) in hair:
            continue
        near = min((math.hypot(i, j) for i in range(-4, 5) for j in range(-4, 5) if (x + i, y + j) in hair), default=9)
        if near < 4.6:
            k = 1 - near / 5
            r, g, b = layer.rgb(x, y)
            layer.put(x, y, (r + (30 + r * 0.9) * k, g + (7 + g * 0.3) * k, b))


RAMPS["ember"] = ramp((44, 8, 4), (124, 28, 6), (206, 78, 12), (246, 158, 40), (255, 232, 150))


def walker(key, layer, plain, ctx):
    """Cold starlight streams off the wings and the stars in them have rays."""
    group, number = place(key)
    wing = pixels(plain, lambda r, g, b: b > g * 1.35 and b >= r * 1.05)
    if len(wing) < 300:
        return
    edge = {p for p in wing if not plain.solid(p[0], p[1] - 1) and not plain.solid(p[0], p[1] - 3)}
    burn(layer, edge, 4.5, group * 7 + number, "cold", wind=-0.8, sway=2.0, fine=2.2, gap=0.3, glow=0.7, behind=plain.solid)
    stars = [star for star in parts_of(pixels(plain, lambda r, g, b: r > 170 and b > 170 and g < 235)) if len(star) > 8]
    centres = [tuple(round(sum(v) / len(star)) for v in zip(*star)) for star in stars]
    # the two large stars, not the sparks of his spell
    inside = [(x, y) for x, y in centres if sum(p in wing for p in ((x - 6, y), (x + 6, y), (x, y - 6), (x, y + 6))) > 2]
    for cx, cy in inside[:2] if len(stars) < 9 and group not in (4, 20) else ():
        for d in range(1, 9):
            t = 1 - d / 9
            for p in ((cx + d, cy), (cx - d, cy), (cx, cy + d), (cx, cy - d)):
                if plain.solid(*p):
                    layer.put(*p, RAMPS["cold"](0.45 + 0.55 * t))


# ----------------------------------------------------------------------------------- Preserve
def unpaint(layer, plain, where, at, angle):
    """Give the pixels for which where(dx, dy) holds, measured from the turned head, their old colour."""
    for x, y in pixels(plain, lambda r, g, b: True):
        if where(*turned((0, 0), x - at[0], y - at[1], -angle)) and layer.rgb(x, y) != plain.rgb(x, y):
            layer.put(x, y, plain.rgb(x, y))


def wolf(key, layer, plain, ctx):
    """A grey wolf of the old pack runs at his far side, half a step behind."""
    group, number = place(key)
    other = ctx.pose("other", group, number + 1 if group in (0, 1, 2) else number)
    left, top, right, bottom = other.getbbox()
    px = other.load()
    for y in range(top, bottom):
        for x in range(left, right):
            c, p = px[x, y], (x - 15, y - 8)
            if c[3] and not plain.solid(*p):
                near = plain.solid(p[0] + 1, p[1]) or plain.solid(p[0], p[1] + 1) or plain.solid(p[0] + 2, p[1] + 2)
                layer.put(*p, [v * (0.42 if near else 0.74) for v in c[:3]])
    if ctx.small:
        return
    for n, dark in enumerate(plain.px):             # his shadow
        x, y = n % plain.w - 15, n // plain.w - 8
        if dark in (1, 4, 6, 7) and x >= 0 and y >= 0 and layer.px[y * layer.w + x] in (0, 1, 5, 7) and not layer.solid(x, y):
            layer.px[y * layer.w + x] = 4 if dark in (4, 6) else 1
            layer.changed.add((x, y))


def waspwort(key, layer, plain, ctx):
    """Thorns grow out of the stalk, the longest at its foot, and out of the outer leaves on the ground."""
    x, y, angle, view = ctx.at
    im, pivot = spike()
    earthy = pixels(plain, lambda r, g, b: r > b * 1.2 and g > b * 1.05 and r < g * 1.75 and luma((r, g, b)) > 18, (0, y, plain.w, plain.h))
    if len(earthy) < 80:
        return
    ground = max(j for _, j in earthy)
    foot = sorted(i for i, j in earthy if j > ground - 5)
    foot = foot[len(foot) // 2]
    # upwards from the foot, row by row: the stalk is what goes on from the piece below
    at, stalk = foot, {}
    for level in range(ground - 12, y + 5, -1):
        row = [i for i, j in earthy if j == level and abs(i - at) < 9]
        if len(row) < 3 or abs(sum(row) / len(row) - foot) > 26:
            break
        at = sum(row) / len(row)
        stalk[level] = min(row), max(row)
    for n, level in enumerate(range(ground - 14, y + 5, -9)):
        if level in stalk:
            side = n % 2
            layer.stamp(im, (1.3, 1.2, 1.05, 0.9)[min(3, n)], (-52, 56)[side], pivot, (stalk[level][side] + (3, -3)[side], level + 2), cover=0.4, tone=THORN)
    for side in () if ctx.small else (-1, 1):       # too small to see on the map, where they would come and go
        for out, lean, size in ((17, 34, 1.0), (28, 58, 0.8)):
            column = foot + side * out
            tops = [j for i, j in earthy if abs(i - column) < 2 and j > ground - 24]
            if tops:
                layer.stamp(im, size, side * lean, pivot, (column, min(tops) + 4), cover=0.4, tone=THORN)


THORN = (38, 96, 206)


@functools.lru_cache(maxsize=None)
def open_wings(pose):
    """Its own wings as it flies, in the colour of its wing covers."""
    im = pose("other", 0, 0)
    upper = pieces.cut(im, (182, 163, 240, 220), lambda x, y, c: x < 237 and 176 + (x - 186) * 0.66 < y < 219)
    return pieces.tinted((upper, (56, 55)), (206, 40, 50), 0.95)


def mantis(key, layer, plain, ctx):
    """It stands with its wings spread."""
    x, y, angle, view = ctx.at
    im, pivot = open_wings(ctx.pose)
    root = turned((x, y), -2, 11, angle)
    if view == "f":
        other = pieces.flip((im, pivot))
        layer.stamp(im, 0.95, -8, pivot, root, behind=True, cover=0.4, tone=WING)
        layer.stamp(other[0], 0.95, 8, other[1], root, behind=True, cover=0.4, tone=WING)
        return
    layer.stamp(im, 0.9, angle + 14, pivot, (root[0] + 2, root[1]), behind=True, cover=0.4, tone=[v * 0.7 for v in WING])
    layer.stamp(im, 1.0, angle - 14, pivot, root, behind=True, cover=0.4, tone=WING)


WING = (30, 76, 142)


def archer(key, layer, plain, ctx):
    """A high collar of leaves."""
    x, y, angle, view = ctx.at
    unpaint(layer, plain, lambda i, j: j < -8 or abs(i) < 9 and j < 11, (x, y), angle)
    fan = (-84, -56, -28, 0, 28, 56, 84) if view in ("f", "b") else (-112, -86, -60, -34, -8, 18)
    for n, lean in enumerate(fan):
        im, pivot = quill(((52, 96, 34), (84, 128, 48))[n % 2], 0.95, 0.95)
        layer.stamp(im, 0.27, angle + lean, pivot, turned(turned((x, y), 0 if view else -3, 9, angle), 0, -2, lean), behind=True, cover=0.4, tone=(20, 62, 150))


def dragon(key, layer, plain, ctx):
    """Emerald crystals along his back and down his neck, and a low crest."""
    x, y, angle, view = ctx.at
    im, pivot = crystals((70, 224, 150))
    for px, py, lean, size in () if ctx.small or view == "f" else spine(key, layer, x, y):
        layer.stamp(im, size, lean, pivot, (px, py), behind=True, cover=0.4, tone=(24, 110, 236))
    if view == "r":
        return
    for dx, dy, lean, size in ((-15, 27, -70, 0.5), (-15, 12, -58, 0.62), (-8, -8, -30, 0.8)):
        layer.stamp(im, size, angle + (0 if view == "f" else lean), pivot, turned((x, y), 0 if view == "f" else dx, dy, angle), behind=True, cover=0.4, tone=(24, 110, 236))


SITTING = ((210, 231, -40, 0.62), (197, 243, -50, 0.85), (187, 257, -72, 0.62))        # he sits on one spot in these frames


def spine(key, layer, x, y):
    """Where the crystals of his back stand: on the hind part, clear of the wings."""
    if not (key.startswith("0.") or key == "20.1"):
        return SITTING
    out = []
    for dx, lean, size in ((-70, -2, 0.6), (-87, -8, 0.8), (-104, -14, 0.6)):
        top = next((py for py in range(y + 12, y + 75) if layer.solid(x + dx, py) and layer.solid(x + dx, py + 3)), None)
        if top:
            out.append((x + dx, top + 3, lean, size))
    return out


UNITS = {"nightWarden": warden, "venomDancer": dancer, "rendingHunter": hunter, "oathCrusader": crusader,
         "dreadMare": mare, "starWalker": walker, "packWolf": wolf,
         "thornWaspwort": waspwort, "hunterMantis": mantis, "groveArcher": archer, "emeraldDragon": dragon}
