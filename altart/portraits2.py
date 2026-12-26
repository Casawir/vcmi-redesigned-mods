"""Portraits of the other units of the new towns; the rules are those of portraits.py."""
import functools
import math

from PIL import Image, ImageChops, ImageFilter

from . import more
from . import pieces
from . import portraits
from .engine import luma
from .portraits import MASK, ORIGINAL, SCENERY, Z, behind, cut, darken, layered, place, polygon, relight, shift
from .units import RAMPS, Picture, burn

TWO = 58, 64
POSE = [None]    # pose(name, group, number) gives a battle picture of another unit of the same town


def area(*points):
    return polygon(TWO, *points).resize(TWO, Image.Resampling.BOX)


@functools.lru_cache(maxsize=None)
def painted(number):
    """A portrait of the game's own creatures."""
    d = pieces.sheet("twcrport.def")
    w, h, px = d["frames"][d["groups"][0][1][number][1]]
    im = Image.new("RGB", (w, h))
    im.putdata([d["palette"][i] for i in px])
    return im


def part(number, *points, horn=False):
    """A piece of a game portrait inside the outlines, at Z times the size. horn: without the red skin round it."""
    mask = polygon(TWO, *points)
    if horn:
        red = Image.new("L", TWO)
        red.putdata([255 if c[0] > c[1] * 1.5 else 0 for c in painted(number).getdata()])
        mask = ImageChops.subtract(mask, red.resize(mask.size, Image.Resampling.BICUBIC).point(lambda v: max(0, min(255, (v - 96) * 4))))
    return cut(painted(number), mask)


def lowered(rec, figure, down):
    """Move the figure down to make room above it. Returns the picture and the moved mask."""
    pic = SCENERY[0].convert("RGB").copy()
    pic.paste(rec.convert("RGB"), (0, down), figure)
    mask = Image.new("L", TWO)
    mask.paste(figure, (0, down))
    return pic, mask


def big(piece):
    """A piece of a sprite at Z times the size, its edge softened."""
    im, pivot = piece
    im = im.convert("RGBa").resize((im.width * Z, im.height * Z), Image.Resampling.BICUBIC).convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda v: max(0, min(255, (v - 96) * 4))))
    return im, pivot


def front(picture, element, cast=0.45, rim=0.35, keep=None):
    """Paint the element before the figure, with its shadow and a dark edge away from the light."""
    alpha = element.getchannel("A")
    if keep:
        alpha = ImageChops.multiply(alpha, ImageChops.invert(keep))
    lit = ImageChops.subtract(alpha, shift(alpha, 1, -1))
    body = darken(element, lit, rim)
    under = darken(picture, ImageChops.subtract(shift(alpha, -1, 2, 1.0), alpha), cast)
    return Image.composite(body, under, alpha)


def own_scenery(rec, *outline):
    """The figure alone repainted: the subtraction takes the Highlands' mountain for a part of it."""
    figure = area(*outline)
    return Image.composite(rec.convert("RGB"), ORIGINAL[0].convert("RGB"), figure), figure


def lighter(*masks):
    out = masks[0]
    for m in masks[1:]:
        out = ImageChops.lighter(out, m.getchannel("A") if m.mode == "RGBA" else m)
    return out


# ------------------------------------------------------------------------------------ Highlands
def whaler(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(30, 1), (37, 3), (41, 10), (42, 18), (45, 26), (50, 33), (55, 43), (59, 50), (59, 65), (-1, 65),
                                    (-1, 48), (6, 36), (8, 31), (14, 28), (12, 20), (13, 14), (20, 12), (24, 13), (26, 7)])
    horn = part(57, [(9, -1), (14, -1), (18, 3.6), (26, 4), (32, 7), (33, 11), (28, 12), (22, 10.4), (15, 9.4), (11, 5)], horn=True)
    near = place(horn, TWO, (31, 9), (27.5, 11.5), 0.8, 20)
    far = place(horn, TWO, (31, 9), (39, 11.5), 0.64, -20, True)
    horns = relight(layered(far, near), (44, 128, 224), (206, 190, 164), 0.3)
    MASK[0] = lighter(figure, horns)
    return behind(pic, horns, figure)


def huskarl(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(17, 3), (24, 2), (31, 5), (36, 11), (41, 16), (43, 24), (52, 29), (59, 40), (59, 65), (10, 65),
                                    (10, 50), (4, 42), (-1, 38), (-1, 22), (8, 20), (15, 24), (15, 14), (13, 10)])
    wing, pivot = big(pieces.flip(pieces.spread_wing()))
    wing = relight(place(wing, TWO, pivot, (22.5, 16), 0.66, -4), (56, 150, 238), (196, 202, 214), 0.5)
    MASK[0] = lighter(figure, wing)
    return front(pic, wing, rim=0.45)


def night_falcon(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(-1, -1), (8, -1), (12, 14), (17, 17), (19, 10), (28, 3), (38, 1), (50, 5), (58, 12), (58, 17), (50, 17),
                                    (43, 25), (45, 40), (40, 65), (-1, 65)])
    before = ORIGINAL[0].convert("RGB")
    violet = {(x, y) for y in range(64) for x in range(58) if (c := before.getpixel((x, y)))[0] > c[1] * 1.3 and c[0] > c[2] * 1.7
              and c[0] > 60 and figure.getpixel((x, y)) > 127}
    edge = {p for p in violet if (p[0], p[1] - 3) not in violet or (p[0] - 3, p[1]) not in violet or (p[0] + 3, p[1]) not in violet}
    pic, flames = cold_fire(pic, figure, edge, 9, "dusk", fine=3.6, gap=0.25, glow=0.6)
    snow = area([(47, 17), (59, 17), (59, 65), (37, 65), (38, 42), (42, 28)])
    MASK[0] = ImageChops.subtract(lighter(figure, flames), snow)
    return pic


def spots(points):
    mask = Image.new("L", TWO)
    for x, y in points:
        if 0 <= x < 58 and 0 <= y < 64:
            mask.putpixel((x, y), 255)
    return mask


def cold_fire(pic, figure, source, height, colours="cold", phase=3, glow=0.95, fine=3.0, gap=0.25, soft=0.5):
    """Flames painted on a portrait, softened as the rest of the picture."""
    paint = Picture(pic, figure)
    seen = burn(paint, source, height, phase, colours, sway=3.0, gap=gap, glow=glow, fine=fine)
    drawn = paint.result().convert("RGB").filter(ImageFilter.GaussianBlur(soft))
    mask = spots(seen).filter(ImageFilter.GaussianBlur(soft)).point(lambda v: min(255, int(v * 1.35)))
    return Image.composite(drawn, pic.convert("RGB"), mask), spots(seen)


def warm(limit=1.5, bright=110):
    before = ORIGINAL[0].convert("RGB")
    return {(x, y) for y in range(64) for x in range(58) if (c := before.getpixel((x, y)))[0] > c[2] * limit and c[0] > bright and c[0] > c[1] * 1.15}


def arena_champion(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(14, 8), (22, 7), (28, 12), (29, 1), (41, -1), (59, 12), (59, 65), (-1, 65), (-1, 40), (5, 30), (11, 22)])
    hot = {p for p in warm(1.9, 120) if figure.getpixel(p) > 127}
    before = pic
    pic, flames = cold_fire(pic, figure, hot, 7, fine=3.2, glow=0.74, gap=0.3)
    # the flames stand on the shoulders and behind him: head and breastplate stay in front of them
    body = area([(13, 9), (17, 5), (24, 5), (28, 10), (29, 18), (36, 24), (46, 30), (44, 48), (36, 64), (18, 64), (15, 44), (17, 32), (13, 24)]).filter(ImageFilter.GaussianBlur(0.8))
    pic = Image.composite(before, pic, body)
    MASK[0] = lighter(figure, flames)
    return pic


def jarl(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(20, -1), (40, -1), (41, 8), (39, 14), (46, 21), (54, 30), (59, 41), (59, 65), (-1, 65), (-1, 25), (8, 21), (17, 21), (20, 15), (19, 8)])
    fur = part(98, [(26, 26), (58, 26), (58, 50), (26, 50)])
    left = area([(-1, 25), (6, 20.5), (13, 19.5), (19, 21), (24, 27), (27, 35), (24, 39), (21, 36.5), (19, 41), (16, 38), (13, 43), (10, 39.5), (6, 44), (4, 40), (-1, 43)])
    right = area([(41, 22), (46, 20.5), (52, 26), (59, 37), (59, 52), (56, 47), (54, 49), (51, 42.5), (48, 43), (46, 37), (43, 36), (41, 30)])
    one = place(fur, TWO, (42, 38), (12, 32), 1.0, 14)
    two = place(fur, TWO, (42, 38), (49, 35), 1.0, -40, True)
    one.putalpha(ImageChops.multiply(one.getchannel("A"), left))
    two.putalpha(ImageChops.multiply(two.getchannel("A"), right))
    fur = relight(layered(one, two), (26, 74, 160), (150, 104, 62), 0.45)
    MASK[0] = figure
    return front(pic, fur, cast=0.6, rim=0.5)


def obsidian_dragon(rec, figure, scenery, archive):
    hot = warm(1.8, 130)
    pic, flames = cold_fire(rec.convert("RGB"), figure, hot, 7, "ice", fine=3.2, gap=0.35, glow=0.85)
    MASK[0] = area([(-1, 5), (20, 7), (30, 0), (40, 5), (50, 16), (59, 24), (59, 36), (48, 42), (46, 65), (-1, 65)])
    return pic


def fallen_valkyrie(rec, figure, scenery, archive):
    pic, figure = own_scenery(rec, [(20, 4), (27, 1), (36, 4), (39, 12), (45, 24), (50, 33), (57, 40), (59, 44), (59, 65), (-1, 65), (-1, 54), (6, 43),
                                    (12, 38), (14, 28), (17, 18), (18, 10)])
    feathers = part(15, [(31, 0), (37, 0), (46, 1), (58, 6), (58, 45), (49, 45), (43, 38), (40, 28), (37, 17), (30, 9)])
    right = place(feathers, TWO, (36, 8), (38, 14), 0.98, 6)
    left = place(feathers, TWO, (36, 8), (19, 14), 0.98, -6, True)
    wings = relight(layered(right, left), (8, 34, 122), (88, 88, 108), 0.75)
    MASK[0] = lighter(figure, wings)
    return behind(pic, wings, figure)


# ---------------------------------------------------------------------------------------- Ruins
def fan(items, size, tone):
    """Several leaves or feathers of one sprite source, each lit alike, the first at the back."""
    out = None
    for (im, pivot), at, scale, angle in items:
        leaf = relight(place(im, size, pivot, at, scale, angle), tone)
        alpha = leaf.getchannel("A")
        dark = darken(leaf, ImageChops.subtract(alpha, shift(alpha, 1, -1)), 0.5)
        dark.putalpha(alpha)
        if out:
            shade = shift(alpha, -1, 1, 0.8)
            low = darken(out, shade, 0.4)
            low.putalpha(out.getchannel("A"))
            out = low
            out.alpha_composite(dark)
        else:
            out = dark
    return out


def tribal_warrior(rec, figure, scenery, archive):
    im, (px, py) = pieces.feather()
    items = []
    for n, a in ((0, -62), (4, 62), (1, -31), (3, 31), (2, 0)):
        colour = ((206, 38, 28), (232, 204, 158))[n % 2]
        feather = big(pieces.tinted((im, None), colour, 0.8))[0]
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        items.append(((feather, (px, py)), (28.5 + 4.5 * s, 23.5 - 4 * c), 0.23, a))
    crest = fan(items, TWO, (40, 104, 196))
    MASK[0] = lighter(figure, crest)
    return behind(rec, crest, figure, rim=0.2)


def venom_cockatrice(rec, figure, scenery, archive):
    horn = part(56, [(16, 4), (22, 1), (30, 0.6), (36, 5), (36.5, 11), (33, 13), (31, 8), (26, 6.6), (21, 9.6), (19.6, 15), (21.6, 20.4), (26.5, 22.6),
                     (26.5, 25.8), (20, 25), (15, 19), (14, 10)], horn=True)
    horn = relight(place(horn, TWO, (34, 10), (31, 20.5), 0.86, -14), (52, 142, 226), (208, 196, 172), 0.35)
    MASK[0] = lighter(figure, horn)
    return front(rec, horn, cast=0.6, rim=0.45)


def greenwood_archer(rec, figure, scenery, archive):
    items = []
    for (x0, x1), a, colour in (((34, 58), -82, (196, 80, 24)), ((56, 84), 82, (196, 80, 24)), ((8, 34), -42, (228, 146, 40)),
                                ((8, 34), 42, (228, 146, 40)), ((56, 84), 0, (214, 104, 28))):
        im, pivot = big(pieces.tinted(pieces.fronds(x0, x1), colour, 0.9))
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        items.append(((im, (pivot[0], 28)), (31.5 + 9 * s, 20 - 8 * c), 0.62, a))
    leaves = fan(items, TWO, (36, 92, 190))
    pic = rec.convert("RGB")
    skin = Image.new("L", TWO)      # antlers, arms and the bow belt keep their own colours
    skin.putdata([255 if r > g * 1.05 and r > 90 and f > 127 else 0 for (r, g, b), f in zip(ORIGINAL[0].convert("RGB").getdata(), figure.getdata())])
    pic = Image.composite(ORIGINAL[0].convert("RGB"), pic, skin)
    MASK[0] = lighter(figure, leaves)
    return behind(pic, leaves, figure, rim=0.2)


def ravenous_wendigo(rec, figure, scenery, archive):
    face = area([(30, 26.5), (45, 26.5), (45.5, 33), (44, 42), (42, 50), (38.5, 57), (36, 56), (33, 49), (30, 41), (28.5, 33)]).filter(ImageFilter.GaussianBlur(0.6))
    before = ORIGINAL[0].convert("RGB")
    order = sorted(luma(before.getpixel((x, y))) for y in range(64) for x in range(58) if face.getpixel((x, y)) > 127)
    low, high = order[len(order) // 12], order[-len(order) // 12]
    skull = Image.new("RGB", TWO)
    skull.putdata([c if c[0] > c[1] * 1.7 and c[0] > 60 else more.SKULL(max(0.0, min(1.0, (luma(c) - low) / (high - low))))
                   for c in before.getdata()])
    pic = Image.composite(skull, rec.convert("RGB"), face)
    eyes = {(x, y) for y in range(28, 42) for x in range(26, 48) if (c := before.getpixel((x, y)))[2] > 130 and c[2] > c[0] * 1.3}
    socket = spots({(x + i, y + j) for x, y in eyes for i in (-1, 0, 1) for j in (-1, 0, 1)}).filter(ImageFilter.GaussianBlur(0.7))
    pic = Image.composite(Image.new("RGB", TWO, (30, 8, 4)), pic, socket)
    for x, y in eyes:
        pic.putpixel((x, y), (255, 190, 60) if luma(before.getpixel((x, y))) > 110 else (232, 70, 16))
    MASK[0] = figure
    return pic


def moss_colossus(rec, figure, scenery, archive):
    items = []
    for (x0, x1), at, size, a in (((56, 84), (49, 19), 0.55, 14), ((8, 34), (30, 13), 0.5, -6), ((34, 58), (13, 21), 0.8, -8)):
        im, pivot = big(pieces.fronds(x0, x1))
        items.append(((im, (pivot[0], 28)), at, size, a))
    ferns = fan(items, TWO, (28, 86, 184))
    MASK[0] = lighter(figure, ferns)
    return front(rec, ferns, cast=0.6, rim=0.3)


# ------------------------------------------------------------------------------------ Cathedral
def flagellant(rec, figure, scenery, archive):
    im, pivot = big(more.hood(POSE[0]))
    hood = relight(place(im, TWO, pivot, (19.2, 16.4), 1.2, 2), (66, 120, 188), (206, 176, 122), 0.6)
    for x, y in ((22, 15), (23, 15), (24, 15), (25, 15), (23, 16), (24, 16)):      # the slit for the eyes
        hood.putpixel((x, y), (30, 20, 12, 255))
    body = area([(0, 0), (37, 0), (37, 40), (58, 40), (58, 64), (0, 64)])      # the fork alone would be a loose bit on the small picture
    MASK[0] = ImageChops.multiply(lighter(figure, hood), body)
    return front(rec, hood, cast=0.5, rim=0.3)


def tormentor(rec, figure, scenery, archive):
    before = ORIGINAL[0].convert("RGB")
    wood = Image.new("L", TWO)
    wood.putdata([255 if 40 < r < 150 and g * 1.35 < r < g * 2.7 else 0 for r, g, b in before.getdata()])
    pic = Image.composite(before, rec.convert("RGB"), wood)
    blade = area(BLADE)
    marks = [(x, y) for y in range(64) for x in range(58) if blade.getpixel((x, y)) > 100]
    order = sorted(luma(before.getpixel(p)) for p in marks)
    low, high = order[len(order) // 12], order[-len(order) // 12]
    hot = pic.copy()
    for p in marks:
        hot.putpixel(p, RAMPS["fire"](max(0.0, min(1.0, 0.1 + 0.6 * (luma(before.getpixel(p)) - low) / (high - low)))))
    MASK[0] = figure
    return Image.composite(hot, pic, blade)


BLADE = [(9, 33), (12, 30), (20, 30), (25, 38), (28, 46), (22, 49), (15, 46), (11, 41)]


def heretic_hunter(rec, figure, scenery, archive):
    im, pivot = big(pieces.tinted(pieces.plume(), (226, 214, 190)))
    plume = relight(place(im, TWO, pivot, (30.5, 16), 1.12, -24), (66, 146, 224))
    MASK[0] = lighter(figure, plume)
    return front(rec, plume, cast=0.5, rim=0.35)


def three_headed_chimera(rec, figure, scenery, archive):
    first = rec
    rec, moved = lowered(rec, figure, 11)
    head = cut(first.convert("RGB"), ImageChops.multiply(figure, area([(30, 8), (44, 8), (58, 14), (58, 46), (48, 46), (45, 32), (38, 40), (30, 42), (24, 30)])))
    figure = moved
    up = place(head, TWO, (34, 28), (28, 20), 0.86, -14)
    down = place(head, TWO, (34, 28), (30, 54), 0.86, 16)
    heads = layered(up, down)
    MASK[0] = lighter(figure, heads)
    return behind(rec, heads, figure, contact=0.45)


def exorcist(rec, figure, scenery, archive):
    before = ORIGINAL[0].convert("RGB")
    pic = rec.convert("RGB").copy()
    fire = {(x, y) for y in range(0, 14) for x in range(40, 54) if (c := before.getpixel((x, y)))[0] > 170 and c[0] > c[2] * 1.9}
    for y in range(64):
        for x in range(58):
            r, g, b = before.getpixel((x, y))
            if (x, y) not in fire and figure.getpixel((x, y)) > 127 and r > 110 and r > g * 1.45:
                pic.putpixel((x, y), tuple(int(min(255, luma((r, g, b)) * k)) for k in (0.75, 1.0, 1.8)))
    pic, figure = lowered(pic, ImageChops.subtract(figure, spots({(x, y) for y in range(0, 9) for x in range(40, 56)})), 10)
    root = {(x, y) for x in range(44, 50) for y in range(19, 23)}
    pic, flames = cold_fire(pic, figure, root, 13, "holy", fine=2.4, gap=0.0, glow=1.0, soft=0.4)
    MASK[0] = lighter(figure, flames)
    return pic


def arbiter(rec, figure, scenery, archive):
    im, pivot = big(pieces.tinted(pieces.spread_wing(), (230, 196, 128)))
    right = place(im, TWO, pivot, (38, 30), 0.96, 4)
    left = place(im, TWO, pivot, (21, 30), 0.96, -4, True)
    wings = relight(layered(right, left), (40, 124, 216))
    MASK[0] = lighter(figure, wings)
    return behind(rec, wings, figure)


LARGE = {"whaler": whaler, "huskarl": huskarl, "nightFalcon": night_falcon, "arenaChampion": arena_champion, "jarl": jarl,
         "obsidianDragon": obsidian_dragon, "fallenValkyrie": fallen_valkyrie, "tribalWarrior": tribal_warrior,
         "venomCockatrice": venom_cockatrice, "greenwoodArcher": greenwood_archer, "ravenousWendigo": ravenous_wendigo,
         "mossColossus": moss_colossus, "flagellant": flagellant, "tormentor": tormentor, "hereticHunter": heretic_hunter,
         "threeHeadedChimera": three_headed_chimera, "exorcist": exorcist, "arbiter": arbiter}
SMALL = {"whaler": (4, 1, 58, 55), "huskarl": (0, 0, 54, 54), "nightFalcon": (3, 0, 58, 55), "arenaChampion": (0, 0, 54, 54),
         "jarl": (2, 0, 57, 55), "obsidianDragon": (0, 0, 58, 58), "fallenValkyrie": (0, 0, 58, 58),
         "tribalWarrior": (2, 0, 56, 54), "venomCockatrice": (4, 6, 54, 56), "greenwoodArcher": (4, 0, 58, 54),
         "ravenousWendigo": (2, 0, 58, 56), "mossColossus": (12, 10, 58, 56), "flagellant": (0, 2, 44, 46),
         "tormentor": (4, 4, 50, 50), "hereticHunter": (6, 1, 54, 49), "threeHeadedChimera": (8, 10, 58, 60),
         "exorcist": (6, 5, 54, 53), "arbiter": (2, 4, 56, 58)}
portraits.LARGE.update(LARGE)
portraits.SMALL.update(SMALL)
portraits.LIGHT["threeHeadedChimera"] = 1.6
