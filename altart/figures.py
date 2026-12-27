"""The elements of hota.py and wilds.py on the figures of the adventure map.

A figure is enlarged to the size the unit has in battle, gets its element there, and what changed is averaged back down.
"""
from types import SimpleNamespace

from PIL import Image

from . import engine, hota, repaint, wilds

UNITS = {**hota.UNITS, **wilds.UNITS, **repaint.UNITS}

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
}


def enlarged(layer, times, mirrored):
    w, h = round(layer.w * times), round(layer.h * times)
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
        elif gone > 12:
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


def figure(alt_id, layer, plain, pose, number=0, first=None, fight=False, mirrored=True):
    """Draws the element on a map figure. fight: the picture of a fight, else the frame `number` of the figure, whose first
    frame is `first`. mirrored: the unit looks to the left; in battle it looks to the right."""
    times, *heads = FIGURES[alt_id]
    at = heads[fight]
    big, old = enlarged(layer, times, mirrored), enlarged(plain, times, mirrored)
    if at:
        x, y, angle = at
        if fight and mirrored:
            x = layer.w - 1 - x
        dx, dy = moved(first, plain, x, y) if first else (0, 0)
        x, y = (x + dx + 0.5) * times, round((y + dy + 0.5) * times)
        at = (round(big.w - 1 - x if mirrored else x), y, angle, "")
    if alt_id == "packWolf":       # the second wolf is the figure itself
        pose = lambda *_: picture(old)
    UNITS[alt_id](f"2.{number}", big, old, SimpleNamespace(at=at, pose=pose, small=True))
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
    image.putdata([(*layer.palette[i], 255) if i > 7 else (0, 0, 0, 0) for i in layer.px])
    return image
