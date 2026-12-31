"""The elements of the other files on the figures of the adventure map.

A figure is enlarged to the size the unit has in battle, gets its element there, and what changed is averaged back down.
"""
import math
from types import SimpleNamespace

from PIL import Image

from . import engine, hota, more, repaint, units, wilds
from .engine import luma
from .units import ramp


# ------------------------------------------------- units whose battle function goes by fixed places of the battle frames
def kelpie(key, layer, plain, ctx):
    x, y, angle, _ = ctx.at
    im, pivot = units.antlers("s", ctx.picture)
    layer.stamp(im, 0.42, angle, pivot, (x - 1, y - 5), cover=0.3, tone=units.HORN)


def knight(key, layer, plain, ctx):
    x, y, _, _ = ctx.at
    units.penitent_knight(key, layer, plain, (x, y, x, y + 51))


def wendigo(key, layer, plain, ctx):
    """The bare skull. The eye is a single pixel here, so the place of the head is given."""
    x, y, angle, _ = ctx.at
    turn = math.radians(angle)
    face = {}
    for j in range(-9, 10):
        for i in range(-12, 13):
            u, v = i * math.cos(turn) + j * math.sin(turn), j * math.cos(turn) - i * math.sin(turn)
            if (u / 11) ** 2 + (v / 6.5) ** 2 < 1 and (c := plain.rgb(x + i, y + j)):
                face[x + i, y + j] = luma(c)
    order = sorted(face.values()) or [0]
    low, high = order[len(order) // 10], order[-len(order) // 10 - 1]
    for p, l in face.items():
        layer.put(*p, more.SKULL(max(0.0, min(0.85, 0.85 * (l - low) / max(high - low, 1)))))
    for i in range(-3, 4):
        for j in range(-3, 2):
            layer.put(x + i, y + j - 1, (246, 132, 30) if abs(i) < 2 and abs(j) < 2 else (40, 20, 14))


def exorcist(key, layer, plain, ctx):
    """The torch, always in the same corner here, burns white; its sparks go out and its light on the hood turns blue."""
    corner = lambda x, y: x > plain.w * 0.33 and y < plain.h * 0.27
    red = more.pixels(plain, lambda r, g, b: r > 120 and r > g * 1.5 or r > 180 and b < 100)
    fire = {p for p in red if corner(*p)}
    for x, y in more.pixels(plain, lambda r, g, b: True, (0, 0, plain.w, int(plain.h * 0.2))):
        if corner(x, y) and (x, y) not in fire and max(plain.rgb(x, y)) < 90 and not plain.solid(x, y + 5):
            layer.erase(x, y)
    for p in red - fire:
        if p[1] < plain.h * 0.36:
            layer.put(*p, [luma(plain.rgb(*p)) * k for k in (0.75, 1.0, 1.9)])
    if not fire:
        return
    foot = max(y for _, y in fire)
    low = [x for x, y in fire if y > foot - 4]
    middle = round(sum(low) / len(low))
    for p in fire:
        layer.erase(*p)
    root = {(middle + i, foot - j) for i in range(-3, 4) for j in range(0, 5) if abs(i) + max(0, j - 2) < 4}
    for p in root:
        layer.put(*p, units.RAMPS["holy"](0.9))
    units.burn(layer, root, 13, int(key.split(".")[1]), "holy", sway=2.6, fine=2.4, glow=0.96)


UNITS = {**hota.UNITS, **wilds.UNITS, **repaint.UNITS, **more.UNITS, "ragingKelpie": kelpie, "penitentKnight": knight,
         "ravenousWendigo": wendigo, "exorcist": exorcist}

# Parts of a map figure whose colours differ so much from the battle picture's that one recolouring does not suit both:
# which colours of the original figure, and the tones they get from dark to light, taken from the battle picture.
TONES = {
    "ragingKelpie": [(lambda r, g, b: r > b * 1.04, ramp((4, 16, 34), (8, 34, 66), (24, 74, 114), (56, 128, 164), (124, 196, 214))),
                     (lambda r, g, b: r <= b * 1.04, ramp((8, 10, 38), (32, 38, 64), (56, 63, 86), (84, 94, 120), (118, 136, 156)))],
    "greenwoodArcher": [(lambda r, g, b: r < g * 1.22 and r > b * 1.05 and r < 176, ramp((44, 14, 12), (92, 36, 32), (126, 66, 60), (168, 82, 76), (206, 116, 106)))],
    "mossColossus": [(lambda r, g, b: b < r * 1.35, ramp((20, 28, 16), (52, 64, 36), (84, 104, 58), (116, 138, 80), (160, 184, 116)))],
}
SLOTS = {"exorcist": 48, **{name: 72 for name in TONES}}         # palette entries for the new colours


# the head on every frame, for a unit that moves it further than moved() looks
HEADS = {"ravenousWendigo": [(20, 26), (18, 29), (16, 35), (15, 41), (14, 42), (15, 42), (15, 42), (15, 42), (15, 42), (15, 42), (14, 42),
                             (17, 35), (20, 26)]}
# how far a figure is moved to the left in its picture, 64 pixels wide, so that the element fits in
SHIFT = {"arbiter": 7, "fallenValkyrie": 11, "tribalWarrior": 4, "whaler": 2, "ragingKelpie": -5}


def shifted(px, w, h, by):
    row = lambda y: bytes(px[y * w:(y + 1) * w])
    if by > 0:
        return b"".join(row(y)[by:] + bytes(by) for y in range(h))
    return b"".join(bytes(-by) + row(y)[:w + by] for y in range(h)) if by else px


def toned(layer, plain, parts):
    for rule, tones in parts:
        area = {(x, y): luma(c) for y in range(plain.h) for x in range(plain.w) if (c := plain.rgb(x, y)) and rule(*c)}
        order = sorted(area.values()) or [0]
        low, high = order[len(order) // 50], order[-len(order) // 25 - 1]
        for p, l in area.items():
            layer.put(*p, tones(max(0.0, min(1.0, (l - low) / max(high - low, 1)))))


# How many times larger the unit is in battle, or less where a thin element would be lost; the head on the first map frame and on the picture of a fight that is
# attacked from the right, as x, y and angle; no head for the units whose element is placed by colour alone.
FIGURES = {
    "halflingSharpshooter": (1.62, (47, 28, 0), (48, 28, 0)),
    "saboteur": (1.74, (47, 24, 0), (45, 27, 10)),
    "bastionArmadillo": (1.83, (54, 41, 0), (46, 41, 0)),
    "guardianAutomaton": (1.79, (45, 31, 0), (47, 31, 0)),
    "duneDevourer": (1.6, None, None),
    "duelist": (1.91, (48, 19, 0), (45, 21, 0)),
    "azureCouatl": (2.13, (43, 20, 0), (51, 22, 0)),
    "bulwarkDreadnought": (2.02, (65, 13, 0), (41, 9, 0)),
    "koboldGuard": (1.47, (54, 31, 0), (42, 36, 0)),
    "warRam": (1.69, None, None),
    "frostElf": (1.57, (49, 19, 0), (48, 19, 0)),
    "yetiBerserker": (1.45, (41, 26, 0), (47, 21, 0)),
    "warShaman": (1.78, (46, 25, 0), (43, 24, 0)),
    "ragingMammoth": (1.98, (31, 36, 0), (59, 36, 0)),
    "glacierJotunn": (2.05, (49, 17, 0), (45, 17, 0)),
    "nightWarden": (1.4, (53, 21, 0)),
    "venomDancer": (1.69, (46, 21, 0)),
    "rendingHunter": (1.72, (50, 20, 0)),
    "oathCrusader": (1.68, (45, 17, 0)),
    "dreadMare": (1.6, (28, 30, 0)),
    "starWalker": (2.17, None),
    "gnomeSlinger": (1.75, (47, 25, 0)),
    "packWolf": (2.17, None),
    "sabretooth": (1.5, (31, 41, 0)),
    "thornWaspwort": (1.8, (44, 33, 0)),
    "hunterMantis": (2.28, (37, 36, 0)),
    "groveArcher": (2.06, (51, 22, 0)),
    "emeraldDragon": (2.4, (35, 26, 0)),
    "whaler": (1.7, (50, 33, 0)),
    "nightFalcon": (1.96, None),
    "fallenValkyrie": (1.98, (52, 20, 0)),
    "tribalWarrior": (1.54, (50, 28, 0)),
    "venomCockatrice": (1.62, (44, 24, 0)),
    "greenwoodArcher": (1.61, (48, 19, 0)),
    "ragingKelpie": (1.71, (11, 22, 6)),
    "ravenousWendigo": (1.72, (21, 26, 0)),
    "mossColossus": (2.25, None),
    "flagellant": (1.7, (51, 23, 0)),
    "tormentor": (1.93, (57, 37, 0)),        # the blade of the axe
    "hereticHunter": (1.89, (52, 22, 0)),       # the back end of the hat band
    "threeHeadedChimera": (2.23, (28, 32, 0)),
    "exorcist": (1.73, None),
    "penitentKnight": (1.96, (44, 36, 0)),   # the sword under its guard
    "arbiter": (1.82, (46, 18, 0)),
}


def enlarged(layer, times, mirrored):
    w, h = round(layer.w * times), round(layer.h * times)
    if isinstance(layer, engine.Frame):
        image = layer.image.resize((w, h), Image.Resampling.NEAREST)
        return engine.Frame(image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if mirrored else image)
    columns = [min(layer.w - 1, int(x / times)) for x in range(w)]
    if mirrored:
        columns.reverse()
    px = bytearray()
    for y in range(h):
        row = layer.px[(top := min(layer.h - 1, int(y / times)) * layer.w):top + layer.w]
        px += bytes(row[x] for x in columns)
    return engine.Layer(w, h, px, layer.palette)


def reduced(big, layer, times, mirrored):
    """Put on `layer` the average of what was drawn on its enlarged copy."""
    steps = [(i + 0.5) / 5 for i in range(5)]
    done = set()
    for x, y in big.changed:
        p = (int((big.w - 1 - x if mirrored else x) / times), int(y / times))
        if p in done or not (p[0] < layer.w and p[1] < layer.h):
            continue
        done.add(p)
        drawn, gone = [], 0
        for i in steps:
            for j in steps:
                u, v = min(big.w - 1, int((p[0] + i) * times)), min(big.h - 1, int((p[1] + j) * times))
                u = big.w - 1 - u if mirrored else u
                if (u, v) in big.new:
                    drawn.append(big.new[u, v])
                elif (u, v) in big.changed:
                    gone += 1
        if len(drawn) >= 11:
            layer.put(*p, [sum(c[n] for c in drawn) / len(drawn) for n in range(3)])
        elif gone > 12 or gone + len(drawn) > 20:
            layer.erase(*p)


def moved(first, now, x, y):
    """How far the part of the figure around x, y has moved since the first frame."""
    area = [(i, j) for i in range(x - 6, x + 7) for j in range(y - 6, y + 9) if first.solid(i, j)]

    def unlike(step):
        total = 0
        for i, j in area:
            a, b = first.rgb(i, j), now.rgb(i + step[0], j + step[1])
            total += 200 if b is None else min(200, sum(abs(p - q) for p, q in zip(a, b)))
        return total + sum(map(abs, step))
    return min(((dx, dy) for dx in (-3, -2, -1, 0, 1, 2, 3) for dy in (-3, -2, -1, 0, 1, 2, 3)), key=unlike)


def figure(alt_id, layer, plain, town, number=0, first=None, fight=False, mirrored=True):
    """Draws the element on a map figure. fight: the picture of a fight, else the frame `number` of the figure, whose first
    frame is `first`. mirrored: the unit looks to the left; in battle it looks to the right."""
    times, *heads = FIGURES[alt_id]
    pose = town.poses(alt_id)
    toned(layer, plain, TONES.get(alt_id, ()))
    at = heads[fight]
    if at and not fight:
        at = at[0] - SHIFT.get(alt_id, 0), *at[1:]
    big, old = enlarged(layer, times, mirrored), enlarged(plain, times, mirrored)
    if at:
        x, y, angle = at
        if alt_id in HEADS:
            (x, y), first = HEADS[alt_id][number], None
        if fight and mirrored:
            x = layer.w - 1 - x
        dx, dy = moved(first, plain, x, y) if first else (0, 0)
        x, y = (x + dx + 0.5) * times, round((y + dy + 0.5) * times)
        at = (round(big.w - 1 - x if mirrored else x), y, angle, "")
    if alt_id == "packWolf":       # the second wolf is the figure itself
        pose = lambda *_: picture(old)
    UNITS[alt_id](f"2.{number}", big, old, SimpleNamespace(at=at, pose=pose, picture=town.picture, small=True))
    reduced(big, layer, times, mirrored)
    if alt_id == "warShaman":
        crumbs(layer)


def crumbs(layer):
    """Erase what is left of the antlers: groups of a few pixels that touch nothing."""
    for part in wilds.parts_of((x, y) for y in range(layer.h) for x in range(layer.w) if layer.solid(x, y)):
        if len(part) < 9:
            for p in part:
                layer.erase(*p)


def picture(layer):
    image = Image.new("RGBA", (layer.w, layer.h))
    colours = engine.visible(layer.palette)
    image.putdata([colours[i] for i in layer.px])
    return image
