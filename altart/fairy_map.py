"""The elements of fairy.py on the figures of the adventure map, added to the tables of figures.py."""
from . import fairy, figures
from .engine import luma
from .more import pixels


def spots(layer, times, *points):
    """Places of the map figure, which looks to the left, on its enlarged copy, which looks to the right."""
    return [(layer.w - 1 - (x + 0.5) * times, (y + 0.5) * times) for x, y in points]


# --------------------------------------------------------------------------------------- Dusk stag
# for every frame: poll, withers, jaw and chest, and the outline of the antlers
GRAZING = (((36, 26), (44, 32), (34, 34), (39, 39)), ((25, 10), (47, 10), (47, 27), (36, 27), (33, 24), (25, 25))), \
          (((33, 35), (42, 31), (33, 41), (41, 40)), ((20, 20), (42, 20), (42, 32), (34, 34), (20, 34))), \
          (((34, 42), (40, 32), (35, 48), (42, 42)), ((18, 28), (38, 28), (38, 38), (33, 42), (30, 45), (18, 45))), \
          (((34, 46), (40, 34), (36, 52), (41, 44)), ((21, 36), (37, 36), (36, 43), (33, 47), (28, 49), (21, 50)))


def stag(key, layer, plain, ctx):
    """The mane as in battle, following the head down when he grazes."""
    times = figures.FIGURES["ftDuskStag"][0]
    neck, antlers = GRAZING[int(key.split(".")[1]) % len(GRAZING)]
    fairy.coat(layer, plain, lambda p: fairy.inside(*p, spots(layer, times, *antlers)))
    fairy.mane(layer, *(v for point in spots(layer, times, *neck) for v in point), 1.15)


# ------------------------------------------------------------------------------------- Thorn queen
SKIRT = (42, 27), (50, 26), (50, 40), (49, 54), (43, 54), (43, 40)
BODICE = (36, 19), (50, 19), (51, 27), (42, 28), (37, 27)


def queen(key, layer, plain, ctx):
    """A black horse, a crimson dress and the crown of thorns; the blue light that circles her stays."""
    times = figures.FIGURES["ftThornQueen"][0]
    x, y, angle, _ = ctx.at
    skirt, bodice = (spots(layer, times, *part) for part in (SKIRT, BODICE))
    for p in pixels(plain, lambda r, g, b: not b > r * 1.25):
        r, g, b = plain.rgb(*p)
        t = luma((r, g, b)) / 255
        if p[1] < y + 11 and abs(p[0] - x) < 6 or p[1] < y + 5:
            layer.put(*p, (r, g, b))
        elif fairy.inside(*p, skirt):
            layer.put(*p, fairy.CRIMSON(t * 1.1))
        elif fairy.inside(*p, bodice):
            layer.put(*p, fairy.CRIMSON(t * 0.8))
        elif max(r, g, b) - min(r, g, b) < 110:
            layer.put(*p, fairy.BLACK(t * 0.8))
    (hx, hy), = spots(layer, times, (28, 27))
    fairy.thorns(layer, (x, y), angle, (hx, hy, 0))


figures.UNITS.update({**fairy.UNITS, "ftDuskStag": stag, "ftThornQueen": queen})
figures.FIGURES.update({
    "ftNightFae": (1.54, (44, 18, 0)),
    "ftRedCap": (1.57, (51, 23, 0)),
    "ftDuskStag": (2.4, None),
    "ftStormSylph": (1.79, (45, 18, 0)),
    "ftThornSeer": (2.1, (44, 25, 0)),
    "ftThornQueen": (1.7, (42, 15, 0)),
    "ftDuskAurora": (2.11, (51, 16, 0)),
})
figures.SHIFT["ftDuskAurora"] = 14
# the redcap's skin is toned before the figure is enlarged too: reducing it keeps the old pixel on the outline
figures.TONES["ftRedCap"] = [(lambda r, g, b: r > 153 and fairy.fleshed((r, g, b)),      # light skin only: the cane is darker
                              lambda t: fairy.PALLID(0.3 + 0.45 * t))]
figures.SLOTS.update(fairy.SLOTS)
