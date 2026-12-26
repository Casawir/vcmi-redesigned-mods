"""Huskarl, Jarl and the two flail fighters of Highlands (the Flame gladiator and its alternative, the Arena champion)."""
import colorsys
import functools
import math

from PIL import Image

from . import pieces, units
from .engine import EMPTY, luma, noise


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*[t / 255 for t in c])
    return h * 360, s, v


def points(layer, rule):
    """The points of an untouched frame whose colour (hue, saturation, value) fits the rule."""
    fit = {i for i in range(256) if i not in EMPTY and rule(*hsv(layer.palette[i]))}
    return {(n % layer.w, n // layer.w) for n, i in enumerate(layer.px) if i in fit}


def head_space(at):
    """Turns a point of the frame into (right, down) as the head itself has them, whatever its angle."""
    x, y, angle = at[:3]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda p: ((p[0] - x) * c + (p[1] - y) * s, -(p[0] - x) * s + (p[1] - y) * c)


def spot(at, right, down):
    c, s = math.cos(math.radians(at[2])), math.sin(math.radians(at[2]))
    return round(at[0] + right * c - down * s), round(at[1] + right * s + down * c)


def v_of(layer, p):
    return max(layer.rgb(*p)) / 255


def patches(points):
    """Connected groups of points."""
    left = set(points)
    while left:
        patch, front = set(), {left.pop()}
        while front:
            patch |= front
            front = {q for p in front for q in around(p) if q in left}
            left -= front
        yield patch


def around(p, reach=1):
    return ((p[0] + i, p[1] + j) for i in range(-reach, reach + 1) for j in range(-reach, reach + 1) if i or j)


# ------------------------------------------------------------------------------------- Huskarl
@functools.lru_cache(maxsize=None)
def iron_cap():
    """The spiked cap of the Dwarf, without his face."""
    cap = pieces.cut(pieces.pose("cdwarf.def", 2, 0), (190, 202, 208, 214), lambda x, y, c: not (y > 211 and c[0] > c[1] * 1.35))
    return cap, (9, 11)


@functools.lru_cache(maxsize=None)
def round_shield():
    """The Shield of the Dwarven Lords: planks with an iron boss."""
    im = units.h3("artifact.def")[13].convert("RGBA")
    box = im.getbbox()
    im, _ = pieces.tinted((im.crop(box), None), (150, 112, 74), 0.55)
    return im, (im.width / 2, im.height / 2)


red_hair = lambda h, s, v: (h < 9 or h > 350) and s > 0.74 and v > 0.25


def huskarl(key, layer, plain, ctx):
    """The spiked iron cap instead of the red crest, a round shield on the back instead of the third axe."""
    at, view = ctx.at, ctx.at[3]
    red = points(plain, red_hair)
    if view == "d":     # lying: only the crest is seen
        for p in red:
            layer.put(*p, [luma(plain.rgb(*p)) * k + 14 for k in (1.5, 1.5, 1.6)])
        return
    here = head_space(at)
    if view == "f":     # the far side of the crest is in shadow
        red |= {p for p in points(plain, lambda h, s, v: (h < 16 or h > 350) and s > 0.6) if here(p)[1] < -4 and abs(here(p)[0]) < 9}
    crest = {p for p in red if (q := here(p)) and (q[1] < 1 or q[0] < -4 and q[1] < 5) and math.hypot(*q) < 24}
    dark = lambda p: (c := plain.rgb(*p)) and max(c) < 62
    edge = {q for p in crest for q in around(p, 2) if q not in crest and dark(q)}
    edge = {p for p in edge if not any(q not in crest and plain.rgb(*q) and not dark(q) for q in around(p))}
    for p in {q for p in crest for q in around(p)} - crest - edge:       # where the crest was blended with what is behind it
        if (c := plain.rgb(*p)) and (t := hsv(c)) and (t[0] < 22 or t[0] > 340) and t[1] > 0.35 and t[2] < 0.6:
            layer.put(*p, [luma(c)] * 3)
    beard = red - crest
    brown = points(plain, lambda h, s, v: (h < 19 or h > 350) and s > 0.5) - crest - edge
    grown = beard = {p for p in beard if v_of(plain, p) > 0.3 and sum(q in beard for q in around(p)) > 2}
    for _ in range(2):                              # its shaded side
        grown = grown | {p for p in brown if sum(q in grown for q in around(p)) > 3}
    for patch in patches(brown - grown):            # and its tips; the trousers reach lower
        if max(y for _, y in patch) < at[1] + 36 and any(q in grown for p in patch for q in around(p)):
            grown = grown | patch
    for p in brown:                                 # one colour table cannot tell its shadows from the trousers
        fair, l = p in grown, luma(plain.rgb(*p))
        r, _, b = layer.rgb(*p)
        if fair and b >= r * 0.75:
            layer.put(*p, [l * k + 6 for k in (2.3, 1.55, 0.75)])
        elif not fair and r > b and here(p)[1] > 20:
            layer.put(*p, [l * k for k in (1.05, 1.5, 2.2)])
    for p in crest | edge:
        layer.erase(*p)
    crumbs = {q for p in crest for q in around(p, 3) if layer.solid(*q) and dark(q)}
    for _ in range(4):      # thin ends of the crest's outline
        for p in [p for p in crumbs if layer.solid(*p) and sum(layer.solid(*q) for q in around(p)) < 3]:
            layer.erase(*p)
    if key in ("20.0", "20.1"):     # the edge of the raised axe, which only the crest joined to him
        for p in [p for p in points(plain, lambda h, s, v: True) if p[1] < 194]:
            layer.erase(*p)
    im, pivot = round_shield()
    if key in LEANING:
        layer.stamp(im, 0.68, at[2], pivot, LEANING[key], behind=True, cover=0.4, tone=PLANKS)
    else:
        x0, y0, x1, y1 = RAISED.get(key, (0, 0, 0, 0))
        for p in points(plain, lambda h, s, v: s < 0.32 or 24 < h < 50 and s < 0.62):
            q = here(p)
            behind = (q[0] < -8 or q[0] < -5 and q[1] < 5) and -4 < q[1] < 24 and math.hypot(q[0] + 14, q[1] - 9) < 20
            if behind and not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
                layer.erase(*p)
        layer.stamp(im, 0.7, at[2], pivot, spot(at, -14, 10), behind=True, cover=0.4, tone=PLANKS)
    cap, pivot = iron_cap()
    layer.stamp(cap, 1.12, at[2], pivot, spot(at, 0, 1), cover=0.4, tone=IRON, behind=key in ARM_BEFORE_HEAD)
    for x0, y0, x1, y1 in HAFTS.get(key, ()):       # the haft of the raised axe, which the crest used to hide
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for n in range(steps + 1):
            x, y = round(x0 + (x1 - x0) * n / steps), round(y0 + (y1 - y0) * n / steps)
            across = (0, 1) if abs(x1 - x0) > abs(y1 - y0) else (1, 0)
            for k, colour in enumerate(((150, 118, 78), (92, 68, 44))):
                p = x + across[0] * k, y + across[1] * k
                if not layer.solid(*p):
                    layer.put(*p, colour)
    for patch in patches({p for p in points(layer, lambda h, s, v: True) if layer.solid(*p)} | layer.new.keys()):
        if len(patch) < 60:     # a corner of an axe that only the crest joined to him
            for p in patch:
                layer.erase(*p)


LEANING = {"3.0": (172, 222), "3.1": (170, 225), "3.2": (176, 222), "5.0": (178, 216), "5.1": (180, 226)}      # where the shield hangs then
ARM_BEFORE_HEAD = {"11.1", "11.2", "11.3", "12.1", "12.3"}
RAISED = {"11.1": (150, 175, 195, 212), "11.2": (150, 185, 183, 224), "11.3": (160, 185, 187, 223), "12.1": (160, 175, 186, 212),
          "12.2": (150, 185, 177, 218), "12.3": (170, 175, 190, 212)}        # an axe in his hand, not the one on his back
HAFTS = {**{f"0.{n}": [(189, 199, 204, 195)] for n in range(8)}, "11.4": [(210, 200, 214, 212)]}
PLANKS, IRON = (34, 74, 134), (34, 78, 190)


# ------------------------------------------------------------------ Flame gladiator, Arena champion
# The town buries this dwarf in fire on every frame. His body is taken from the town's plain Gladiator, who stands
# the same way on the same place; the fire stays on the ball of the flail and in the sweep of the blow.
def without_fire(burning, plain):
    """burning, plain: the DEFs of the Flame gladiator and of the Gladiator. The first with the pictures of the second."""
    groups = dict(plain["groups"])
    frames = {}
    for group, items in burning["groups"]:
        for number, (_, off) in enumerate(items):
            g, k = (13, number) if group in (17, 18, 19) else (11, number) if group == 12 and number > 4 else (group, number)
            k -= g == 11 and k > 9          # the last flames of the sweep have a frame more
            w, h, px = plain["frames"][groups[g][k][1]]
            frames.setdefault(off, (w, h, bytearray(px)))
    return dict(burning, palette=plain["palette"], frames=frames)


def swept(key):
    group, number = map(int, key.split("."))
    return group in (11, 12) and number > 5 or group in (13, 17, 18, 19) and number > 4


HAND = (206, 222)       # the middle of the sweep


def flail(key, layer, clean, ctx, colours, height=7.0):
    """The iron ball glows and a flame rises from it; the fiery trail of the blow passes behind the body."""
    group, number = map(int, key.split("."))
    at, ramp = tuple(ctx.at[4:6]), units.RAMPS[colours]
    if swept(key):
        hand = HAND
        trail = {p for p in points(ctx.burning, lambda h, s, v: 10 < h < 46 and 0.3 < s and v > 0.4) if math.dist(p, at) > 7 and p[0] > hand[0] - 6}
        side = lambda p: round(math.atan2(p[1] - hand[1], p[0] - hand[0]) * 5)
        reach = {}
        for p in trail:
            reach[side(p)] = max(reach.get(side(p), 0), math.dist(p, hand))
        # its outer edge only: the town fills the whole circle, over the dwarf too
        depth = {p: (reach[side(p)] - r) / 17 for p in trail if (r := math.dist(p, hand)) > 26}
        band = {p for p, d in depth.items() if d < 1 and not clean.solid(*p)}
        for patch in patches(band):
            if number < 9 and (len(patch) < 30 or max(x for x, _ in patch) < hand[0] + 36):
                band = band - patch
        for p in band:
            heat = 0.2 + 0.75 * luma(ctx.burning.rgb(*p)) / 200 * (1 - 0.55 * abs(depth[p] * 2 - 0.8)) - math.dist(p, at) / 420
            layer.put(*p, ramp(min(1, max(0.05, heat))))
    ball = {p for p in (*around(at, 5), at) if math.dist(p, at) < 5.2}
    units.burn(layer, [p for p in ball if p[1] <= at[1] + 1], height, group * 7 + number, colours, sway=2.4, glow=0.95, fine=2.6, gap=0.05)
    for x, y in ball:
        if math.dist((x, y), at) < 4.8:
            c = clean.rgb(x, y) or (40, 40, 40)
            layer.put(x, y, ramp(min(0.8, max(0.0, luma(c) / 170 + (x - at[0] - y + at[1]) / 50))))


def skin(layer, clean, at):
    """The face keeps its own colour."""
    if at[3] == "h":
        return
    x, y = spot(at, {"f": 0, "q": 1}.get(at[3], 6), 9)
    for p in around((x, y), 6):
        if (c := clean.rgb(*p)) and c[0] > c[1] * 1.22 and c[0] > 96:
            layer.put(*p, (min(255, c[0] * 1.2 + 10), c[1] * 1.12 + 6, c[2] * 1.0))


FLAILS = ("flameGladiator", "arenaChampion")


def flame_gladiator(key, layer, plain, ctx):
    skin(layer, plain, ctx.at)
    flail(key, layer, plain, ctx, "fire")


@functools.lru_cache(maxsize=None)
def horsehair(view, z=4, thick=5.2):
    """A gladiator's comb at z times the size: upright strands from the brow over the helmet down to the nape.
    thick: degrees of the circle one strand takes."""
    size, middle = 40 * z, 20 * z
    im = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            dx, dy = (x - middle) / z, (y - middle) / z
            r, a = math.hypot(dx, dy), math.degrees(math.atan2(-dy, dx)) % 360       # 0 front, 90 up, 180 back
            if not 28 < a < (150 if view == "f" else 204):
                continue
            strand = noise("strand", int(a / thick))
            back = max(0.0, (a - 90) / 120)
            foot, top = 7.4, 7.4 + min(1, (a - 20) / 32) * (6.4 - 1.2 * back) + 1.7 * strand
            if foot < r < top:
                k = (0.42 + 0.75 * (r - foot) / (top - foot)) * (0.45 + 0.85 * strand) * (1.15 - 0.6 * back)
                if r < foot + 1.1:      # the gilded holder
                    im.putpixel((x, y), tuple(round(v * (1.1 - 0.6 * back)) for v in (196, 150, 62)) + (255,))
                else:
                    im.putpixel((x, y), tuple(min(255, round(k * v)) for v in (50, 88, 176)) + (255,))
    wide = {"f": 0.3, "q": 0.68}.get(view, 1)
    return im.resize((round(size * wide), size), 0), (middle * wide, middle)


def arena_champion(key, layer, plain, ctx):
    skin(layer, plain, ctx.at)
    x, y, angle, view = ctx.at[:4]
    if view != "h":
        im, pivot = horsehair(view)
        layer.stamp(im, 0.25, angle, pivot, spot(ctx.at, 1 if view == "" else 0, 8), cover=0.4)
    flail(key, layer, plain, ctx, "cold")


# ---------------------------------------------------------------------------------------- Jarl
@functools.lru_cache(maxsize=None)
def pelt():
    """Light and dark of the mane of the Ancient behemoth, around 1."""
    im = pieces.pose("cabehe.def", 2, 0).crop((201, 172, 221, 184)).convert("RGB")
    light = [luma(c) for c in im.getdata()]
    middle = sorted(light)[len(light) // 2]
    return {(n % im.width, n // im.width): min(1.5, v / middle) for n, v in enumerate(light)}, im.size


GREY_FUR = units.ramp((22, 15, 10), (64, 48, 34), (116, 93, 68), (170, 147, 116), (222, 206, 180))


def fur(layer, area, light):
    """Covers the points of `area` with fur; light(x, y) is 0 to 1. Its lower edge is dark, its upper edge bright."""
    grain, (w, h) = pelt()
    for x, y in area:
        hair = sum(grain[(x + (y - i) // 5) % w, (y - i) % h] for i in range(4)) / 4      # drawn out along the hair
        lock = 1.12 if noise("lock", (x + y // 6) // 2) > 0.45 else 0.84
        t = light(x, y) * lock * (0.1 + 0.9 * hair)
        t *= 0.5 if (x, y + 1) not in area or (x - 1, y) not in area else 1.2 if (x, y - 1) not in area else 1
        layer.put(x, y, GREY_FUR(max(0.0, min(1.0, t))))


def jarl(key, layer, plain, ctx):
    """A cloak of fur instead of the blue cape and a mantle of the same fur over his shoulders."""
    x0, y0, _, view = ctx.at
    group, number = map(int, key.split("."))
    if group == 5 and number > 7:       # only the remains of the cape in the fire
        return
    blue = points(plain, lambda h, s, v: 192 < h < 236 and s > 0.4)
    front = view == "f"
    cape = {(x, y) for x, y in blue if x < (181 if front else 186) and y > 186 or x > 212 and y > 225 or front and y > 238}
    tuft = lambda a, n: noise("lock", a // 2, n)
    for x, y in list(cape):
        if (x - 1, y) not in cape and x < 186:              # locks stand out of its edge
            for i in range(1, 2 + round(2.4 * tuft(y, 1))):
                if not plain.solid(x - i, y):
                    cape.add((x - i, y))
        if (x, y + 1) not in cape and y > 246:
            for i in range(1, 1 + round(3 * tuft(x, 2))):
                if not plain.solid(x, y + i):
                    cape.add((x, y + i))
    light = lambda x, y: 0.62 if (c := plain.rgb(x, y)) is None else 0.3 + min(0.55, luma(c) / 190)
    fur(layer, cape, light)
    for p in blue - cape:       # the darkest cloth, which has no colour of its own in the palette
        if (c := layer.rgb(*p)) and c[2] > c[1]:
            layer.put(*p, [luma(c) * k for k in (0.7, 1.25, 0.6)])
    if not (176 <= y0 <= 186 and view in ("", "f")):
        return
    hot = lambda p: (c := plain.rgb(*p)) and (t := hsv(c)) and (t[0] < 34 and t[1] > 0.45 and t[2] > 0.3 or luma(c) > 226)
    mantle = {}
    columns = range(x0 - 26, x0 - 7) if not front else [*range(x0 - 15, x0 - 2), *range(x0 + 10, x0 + 24)]
    for x in columns:
        top = next((y for y in range(y0 - (-3 if front else 0), y0 + 20) if plain.solid(x, y)), None)
        if top is None or hot((x, top)):
            continue
        if not front and plain.solid(x, y0 - 1):       # under his helmet
            top = y0 + 5
        long = 7 + 3.5 * noise("lock", (x - x0) // 3) - ((x - x0) % 3 == 0) * 2.5
        for y in range(top - 2, round(top + long)):
            if y < top or not hot((x, y)):
                mantle[x, y] = 1 - max(0, y - top) / 13
    if len({x for x, _ in mantle}) < 12:        # lost in the blast
        mantle = {}
    collar = {p for p in blue if p[0] >= x0 - 9 and p[1] < y0 + 24}      # the band of cloth under the beard
    for p in collar:
        mantle[p] = 0.42 + luma(plain.rgb(*p)) / 150
    beard = {p for p in mantle if (c := plain.rgb(*p)) and luma(c) > 150 and max(c) - min(c) < 45}
    area = mantle.keys() - beard
    fur(layer, area, lambda x, y: 0.12 + 0.72 * mantle[x, y])
    layer.contact({p for p in area if p[0] < x0 - 6}, 0.6)


UNITS = {"huskarl": huskarl, "flameGladiator": flame_gladiator, "arenaChampion": arena_champion, "jarl": jarl}


# ---------------------------------------------------------------------------- on the adventure map
def figure(layer):
    solid = [(x, y) for y in range(layer.h) for x in range(layer.w) if layer.solid(x, y)]
    top = min(solid, key=lambda p: p[1], default=(0, 0))
    return top, min((x for x, _ in solid), default=0)


def huskarl_on_map(layer, plain):
    (_, top), _ = figure(plain)
    for x, y in points(plain, red_hair) | points(plain, lambda h, s, v: (h < 9 or h > 350) and s > 0.6):
        if y < top + 9:     # the crest becomes the iron cap
            l = luma(plain.rgb(x, y))
            layer.put(x, y, [min(230, (l * 2.1 + 14) * k) for k in (0.96, 0.98, 1.0)] if y < top + 7 else (150, 124, 66))


def jarl_on_map(layer, plain):
    (_, top), left = figure(plain)
    blue = points(plain, lambda h, s, v: 192 < h < 236 and s > 0.4)
    fur(layer, {(x, y) for x, y in blue if y < top + 17 or x > left + 16}, lambda x, y: 0.34 + min(0.5, luma(plain.rgb(x, y)) / 200))


def champion_on_map(layer, plain):
    (x, y), _ = figure(plain)
    im, (px, py) = horsehair("q")
    layer.stamp(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), 0.15, 0, (im.width - px, py), (x, y + 7), cover=0.4)


ON_MAP = {"huskarl": huskarl_on_map, "jarl": jarl_on_map, "arenaChampion": champion_on_map}
