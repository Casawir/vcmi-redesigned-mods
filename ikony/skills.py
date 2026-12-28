"""The icons of the secondary skills drawn here; the others are taken from other mods as they are."""
import colorsys
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from draw import (LARGE, MEDIUM, SMALL, compose, cutout, empty, largest, lightning, machine,
                  on_leather, over, place, resized, smoke, soldier)
import redrawn
import specs


def electromancy(level, _source):
    bolts = [((44, 1), (40, 34), 3, 26), ((10, 3), (26, 44), 7, 22), ((78, 6), (56, 44), 5, 22)]
    helmet = compose((place(cutout("helmet_35890", 8), 62), 42, 60))
    return over(helmet, *[lightning(*b) for b in bolts[:level]])


def mana_reserves(level, _source):
    """a glass flask, fuller with every level"""
    im = place(cutout("flask_239615", 6), 84)
    w, h = im.size
    p, top = im.load(), h - h * .60 * (.34, .68, 1)[level - 1]
    for y in range(h):
        for x in range(w):
            r, g, b, a = p[x, y]
            if not a:
                continue
            v, wave = max(r, g, b) / 255, 1.2 * math.sin(x / w * 6)
            if y > top + wave and 2 <= x <= w - 3:
                k = (y - top) / (h - top + 1)
                s, bright = .92 - max(0, v - .80) * 2.2, min(1, .30 + .75 * v * (1 - .35 * k))
                if y - top - wave < 2.2:
                    s, bright = .55, min(1, bright + .30)
                c = colorsys.hsv_to_rgb(.60 - .05 * (1 - k), max(0, s), bright)
            else:
                c = colorsys.hsv_to_rgb(.55, .12, min(1, v * 1.02))
            p[x, y] = tuple(int(q * 255) for q in c) + (a,)
    return compose((im, 41, 46))


def warfare(level, _source):
    if level == 1:
        return compose((machine("SMCata", 78), 41, 48))
    if level == 2:
        return compose((machine("SMtent", 66), 56, 34), (machine("SMCata", 72), 38, 60))
    return compose((machine("SMtent", 66), 58, 32), (machine("SMCart", 44), 17, 30), (machine("SMCata", 72), 40, 62))


def onslaught(level, _source):
    """a champion with the lance lowered; each level adds a fading copy behind"""
    im = soldier("CCHAMP", 12, 5)
    im = compose((resized(im, (80, round(im.height * 80 / im.width))), 41, 46))
    dx, dy = ((5, -13), (5, -11), (5, -10))[level - 1]
    down = int(-dy * level / 2)
    out = empty()
    for i in range(level, 0, -1):
        copy = im.copy()
        copy.putalpha(im.getchannel("A").point(lambda v, k=(.62, .42, .27)[i - 1]: int(v * k)))
        out.alpha_composite(ImageChops.offset(copy, -dx * i, int(-dy * level / 2 + dy * i)))
    return over(out, ImageChops.offset(im, 0, down))


@functools.lru_cache(maxsize=None)
def _bloody_swords():
    """the crossed blades of the three levels, more bloody each time"""
    rnd = random.Random(3)

    def blade(turn, blood):
        im = cutout("sword_23367", 6).copy()
        if blood:
            p, phase = im.load(), rnd.random() * 9
            for y in range(im.height):
                for x in range(im.width):
                    r, g, b, a = p[x, y]
                    edge = 1 - blood + .05 * math.sin(x * 1.7 + phase) + .05 * math.sin(x * .6 + phase)
                    if a and y / im.height > edge:
                        v = max(r, g, b) / 255
                        p[x, y] = (min(255, int(70 + 175 * v)), int(8 + 50 * v ** 4), int(8 + 40 * v ** 4), a)
        return place(im, 94, turn=turn)

    pairs = ((.20, 0), (.36, .22), (.60, .60))
    return [compose((blade(140, right), 41, 46), (blade(-140, left), 41, 46)) for left, right in pairs]


def revenge(level, _source):
    return _bloody_swords()[level - 1].copy()


def curse(level, source):
    """the objects of the icon from Tides of War, taken off their background and put on a violet cloud"""
    src = source(f"curse-large-{level}").convert("RGB")
    p, objects = src.load(), Image.new("RGBA", src.size)
    q = objects.load()
    for y in range(3, src.height - 2):
        for x in range(3, src.width - 2):
            h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in p[x, y]))
            violet = .72 < h < .97 and s > .32
            brown = .02 < h < .13 and s > .50 and v < .46 and not (level > 1 and 28 < x < 70 and 40 < y < 64)
            if not violet and not brown and v > .06:
                q[x, y] = p[x, y] + (255,)
    alpha = objects.getchannel("A")
    objects.putalpha(largest(alpha) if level < 3 else alpha.filter(ImageFilter.MedianFilter(3)))
    return over(smoke(LARGE), compose((objects, 41, 46.5), sharp=30))


def irresistible_magic(size, level, source):
    """the icon from The Great Expansion with its blue parts turned violet"""
    im = source(f"irresistibleMagic-{size}-{level}").convert("RGBA")
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = p[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if 160 <= h * 360 <= 265 and s > 0.15:
                violet = 262 + (h * 360 - 160) * 30 / 105      # 160-265 becomes 262-292, so the shading stays
                p[x, y] = tuple(round(c * 255) for c in colorsys.hsv_to_rgb(violet / 360, s, v)) + (a,)
    return im


def _bands(stops, at):
    """the colour at a place between the stops (place, colour), as chrome mirrors its surroundings"""
    for (a, c), (b, d) in zip(stops, stops[1:]):
        if at <= b:
            t = max(0, (at - a) / (b - a))
            return tuple(p + (q - p) * t for p, q in zip(c, d))
    return stops[-1][1]


CUP = ((-1, (52, 50, 62)), (-.86, (206, 190, 194)), (-.66, (134, 146, 178)), (-.50, (96, 104, 130)),
       (-.42, (24, 24, 30)), (-.32, (52, 56, 72)), (-.22, (186, 196, 220)), (-.08, (255, 255, 255)),
       (.12, (250, 252, 255)), (.22, (98, 116, 160)), (.46, (152, 170, 206)), (.60, (78, 88, 114)),
       (.68, (22, 22, 28)), (.78, (60, 64, 80)), (.85, (240, 244, 250)), (.93, (84, 84, 104)), (1, (34, 34, 44)))
FOOT = ((-1, (58, 70, 86)), (-.72, (112, 134, 156)), (-.45, (84, 100, 124)), (-.26, (190, 206, 228)),
        (-.05, (255, 255, 255)), (.16, (236, 242, 252)), (.34, (126, 148, 178)), (.62, (92, 112, 134)),
        (.84, (142, 162, 182)), (1, (50, 60, 76)))
BRASS = ((-1, (96, 58, 14)), (-.70, (214, 152, 48)), (-.30, (246, 196, 92)), (0, (255, 242, 168)),
         (.30, (244, 190, 84)), (.72, (206, 142, 42)), (1, (92, 54, 12)))


def orb(height):
    """the game's Orb of Inhibition drawn anew for the large icon: 28 x 41 units, seen from slightly above

    The artifact picture is 41 pixels high, so enlarged it has pixels twice as coarse as the other large icons."""
    k = 5
    unit = height / 41
    w, h = round(28 * unit), height
    im = Image.new("RGBA", (w * k, h * k))
    p, rnd = im.load(), random.Random(7)
    noise = Image.new("L", (22, 22))        # the red smoke in the ball
    noise.putdata([rnd.randint(0, 255) for _ in range(22 * 22)])
    noise = noise.resize((w * k, w * k), Image.BICUBIC).load()

    def ellipse(x, y, cy, rx, ry):
        return (x / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1

    def colour(x, y):
        # the cup: a cylinder with a polished rim, black at its foot
        if abs(x) <= 10.4:
            u = x / 10.4
            drop = 3.6 * math.sqrt(1 - u * u)
            top, bottom = 21.0 + drop, 30.2 + drop
            if top <= y <= bottom:
                t = (y - top) / (bottom - top)
                if t < .10:
                    return tuple(min(255, c * .55 + 125) for c in _bands(CUP, u))
                if t < .17:
                    return tuple(c * .45 for c in _bands(CUP, u))
                c = _bands(CUP, u * (1 - .10 * math.sin(math.pi * t)))
                dark = 1 if t < .62 else max(.10, 1 - (t - .62) * 3.2)
                return tuple(v * max(dark, .50 * max(0, 1 - (u / .30) ** 2)) for v in c)
        # the ball: red smoke inside clear glass
        u, v = x / 12.6, (y - 12.8) / 12.6
        d = math.hypot(u, v)
        if d <= 1:
            nz = math.sqrt(1 - d * d)
            light = max(0, -.5 * u - .6 * v + .62 * nz)
            if d < .90:
                n = noise[int((u + 1) / 2 * (w * k - 1)), int((v + 1) / 2 * (w * k - 1))] / 255 - .5
                heat = max(0, 1 - math.hypot(u - .02, v - .02) / .62)
                bright = .60 + .36 * light + .30 * heat + .34 * n * (.5 + d) - .55 * max(0, d - .62)
                c = colorsys.hsv_to_rgb((.985 + .045 * heat) % 1, 1 - .10 * heat, max(.25, min(1, bright)))
                c = [q * 255 for q in c]
                haze = max(0, 1 - math.hypot(u + .10, v + .80) / .42) * .55      # light caught by the top of the glass
                c = [a + (b - a) * haze for a, b in zip(c, (226, 150, 134))]
            else:
                rim = .24 + .85 * max(0, -.55 * u - .65 * v) ** 2 + .55 * max(0, .80 * u + .40 * v) ** 3
                c = [min(255, a * rim * 1.15) for a in (232, 196, 190)]
            spot = max(0, 1 - math.hypot((u + .43) / .19, (v + .47) / .16))
            return tuple(a + (255 - a) * min(1, spot * 2.4) for a in c)
        # the foot: a wide polished disc with a brass ring
        if ellipse(x, y, 31.6, 10.9, 4.3):
            return 20, 20, 24
        if ellipse(x, y, 31.9, 12.0, 5.0):
            return _bands(BRASS, x / 12.0)
        if ellipse(x, y, 32.3, 12.5, 5.3):
            return 58, 42, 26
        if ellipse(x, y, 33.4, 14, 5.4):
            return tuple(min(255, c * (.80 + .05 * (y - 30))) for c in _bands(FOOT, x / 14))
        if abs(x) <= 14:
            edge = 33.4 + 5.4 * math.sqrt(1 - (x / 14) ** 2)
            if y <= edge + 2.1 and y > 33.4:
                t = (y - edge) / 2.1
                if t < .22:
                    return tuple(c * .42 for c in _bands(FOOT, x / 14))
                return tuple(c * (1.05 - .45 * t) for c in _bands(FOOT, x / 14 * .94))
        return None

    for y in range(h * k):
        for x in range(w * k):
            c = colour((x + .5) / k / unit - 14, (y + .5) / k / unit)
            if c:
                p[x, y] = tuple(int(max(0, min(255, v))) for v in c) + (255,)
    return resized(im, (w, h))


def suppression(size, level):
    """the Orb of Inhibition, larger with every level"""
    if size == "large":
        return on_leather(compose((orb((54, 66, 78)[level - 1]), 41, 46.5), sharp=60), LARGE)
    im = specs.on_dark((specs.piece(126, (28, 34, 40)[level - 1]), 22, 22))
    return im if size == "medium" else im.resize(SMALL, Image.LANCZOS)


# skill: (function, how large the art is on the medium and the small icon)
DRAWN = {"electromancy": (electromancy, 40, 29), "manaReserves": (mana_reserves, 40, 29), "warfare": (warfare, 40, 29),
         "onslaught": (onslaught, 41, 30), "revenge": (revenge, 40, 29), "curse": (curse, 40, 29)}
COPIED = ("anatomy", "championTraining", "eliteTraining", "evasion", "intimidation", "powerBond")


def build(source):
    """-> {file name: picture}; source(name) gives a picture of another mod"""
    out = {}
    for level in (1, 2, 3):
        for skill, (draw, medium, small) in DRAWN.items():
            art = draw(level, source)
            out[f"{skill}-large-{level}"] = on_leather(art, LARGE)
            out[f"{skill}-medium-{level}"] = on_leather(art, MEDIUM, medium)
            out[f"{skill}-small-{level}"] = on_leather(art, SMALL, small)
        for size in ("small", "medium", "large"):
            for skill in COPIED:
                out[f"{skill}-{size}-{level}"] = source(f"{skill}-{size}-{level}")
            for skill in redrawn.LOOK:
                out[f"{skill}-{size}-{level}"] = redrawn.icon(skill, size, level, source)
            out[f"irresistibleMagic-{size}-{level}"] = irresistible_magic(size, level, source)
            out[f"suppression-{size}-{level}"] = suppression(size, level)
        # the small pictures of these four have a second frame inside, so they are shrunk from the medium ones
        for skill in ("championTraining", "eliteTraining", "evasion", "irresistibleMagic"):
            small = out[f"{skill}-medium-{level}"].resize(SMALL, Image.LANCZOS)
            out[f"{skill}-small-{level}"] = small.filter(ImageFilter.UnsharpMask(.6, 45, 0))
    return out
