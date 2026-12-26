"""Portraits of the alternative units with their added element.

The element is always a piece of a painted game picture (another creature's portrait or an artifact),
read from the installed game when the pictures are generated. Rules, the same for every unit:
- cut and turned at 8 times the size, then reduced once, so its edge is as soft as the portrait's own;
- behind or in the grip of the figure: `figure` masks what covers it, with a shadow along that line;
- lit like the portrait: darkest, middle and brightest tone moved onto those of the unit's own metal or horn.
"""
import functools
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

from . import units
from .engine import luma

Z = 8


def polygon(size, *points, inside=True):
    """Soft mask of size (w, h) from outlines given in portrait pixels."""
    mask = Image.new("L", (size[0] * Z, size[1] * Z))
    for outline in points:
        ImageDraw.Draw(mask).polygon([(x * Z, y * Z) for x, y in outline], fill=255)
    return mask


def cut(source, mask):
    """RGBA element at Z times the size: `source` picture, `mask` at the same or Z times the size."""
    big = source.convert("RGB").resize((source.width * Z, source.height * Z), Image.Resampling.BICUBIC)
    if mask.size != big.size:
        mask = mask.resize(big.size, Image.Resampling.BICUBIC).point(lambda v: max(0, min(255, (v - 96) * 4)))
    big.putalpha(mask)
    return big


def place(element, size, pivot, at, scale=1.0, angle=0.0, mirror=False):
    """The element on an empty picture of `size`: `pivot` (source pixels) lands on `at`; angle clockwise."""
    if mirror:
        element = element.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        pivot = element.width / Z - pivot[0], pivot[1]
    c, s = math.cos(math.radians(angle)) / scale, math.sin(math.radians(angle)) / scale
    ax, ay, px, py = at[0] * Z, at[1] * Z, pivot[0] * Z, pivot[1] * Z
    pre = Image.new("RGBa", (size[0] * Z, size[1] * Z))
    pre = element.convert("RGBa").transform(pre.size, Image.Transform.AFFINE,
        (c, s, px - c * ax - s * ay, -s, c, py + s * ax - c * ay), Image.Resampling.BICUBIC)
    return pre.resize(size, Image.Resampling.BOX).convert("RGBA")


def tones(picture, mask, marks=(0.06, 0.5, 0.95)):
    """Dark, middle and bright luma of the masked pixels, and their mean colour."""
    mask = mask.convert("L")
    px = sorted((p[:3] for p, m in zip(picture.convert("RGB").getdata(), mask.getdata()) if m > 160), key=luma)
    mean = [sum(p[n] for p in px) / len(px) for n in range(3)]
    return [luma(px[int(len(px) * m)]) for m in marks], mean


def relight(element, target, colour=None, tint=0.0):
    """Move the element's dark, middle and bright tone to `target`; pull its colour towards `colour`."""
    (a, b, c), _ = tones(element, element.getchannel("A"))
    x, y, z = target
    def curve(l):
        if l <= a: return x * l / max(a, 1)
        if l <= b: return x + (y - x) * (l - a) / max(b - a, 1)
        if l <= c: return y + (z - y) * (l - b) / max(c - b, 1)
        return min(255, z + (l - c) * 0.5)
    k = [v / max(1, luma(colour)) for v in colour] if colour else (1, 1, 1)
    out = []
    for r, g, b_, al in element.getdata():
        l = luma((r, g, b_)); f = curve(l) / max(l, 1)
        out.append(tuple(int(min(255, max(0, v * f * (1 - tint) + curve(l) * q * tint))) for v, q in zip((r, g, b_), k)) + (al,))
    done = element.copy(); done.putdata(out)
    return done


def shift(mask, dx, dy, blur=0.0):
    out = Image.new("L", mask.size); out.paste(mask, (dx, dy))
    return out.filter(ImageFilter.GaussianBlur(blur)) if blur else out


def darken(picture, mask, amount):
    dark = ImageEnhance.Brightness(picture.convert("RGB")).enhance(1 - amount)
    return Image.composite(dark, picture.convert("RGB"), mask)


def behind(portrait, element, figure, cast=0.45, contact=0.5, rim=0.35):
    """Paint the element between the scenery and the figure."""
    alpha = element.getchannel("A")
    # the edge away from the light (upper left) is dark, as on the painted figures
    lit = ImageChops.subtract(alpha, shift(alpha, -1, -1))
    body = darken(element, lit, rim)
    # the figure shades what lies right behind it
    body = darken(body, figure.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.3)), contact)
    base = darken(portrait, ImageChops.multiply(shift(alpha, 1, 2, 1.2), ImageChops.invert(figure)), cast)
    return Image.composite(base, Image.composite(body, base, alpha), figure)


# ------------------------------------------------------------------------------------------- units
def halfdiff(picture, scenery, limit=22):
    diff = ImageChops.difference(picture.convert("RGB"), scenery.convert("RGB"))
    r, g, b = diff.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > limit else 0)


DWARF = [(19, -1), (42, -1), (42.5, 10), (40, 15), (38, 17), (38.5, 21), (42, 19.5), (49, 18.6), (53, 21), (56, 26),
         (59, 33), (59, 65), (-1, 65), (-1, 39), (7, 37.5), (7.5, 31), (14, 27), (17, 20), (21, 18), (24, 17), (20, 10)]
def layered(*pictures):
    out = pictures[0].copy()
    for p in pictures[1:]:
        out.alpha_composite(p)
    return out


# the same dwarf without the scenery between his horns and under his arm, for the small picture
CUTOUT = [(23, -1), (27, -1), (25, 4), (24.6, 9), (26, 11), (27, 8), (29, 5.6), (33, 5.6), (35, 8), (36, 11), (37.8, 9), (37.8, 4),
          (35, -1), (40, -1), (42, 4), (42, 9), (40, 15), (38, 17), (38.5, 21), (42, 19.5), (49, 18.6), (53, 21), (56, 26),
          (59, 33), (59, 65), (16, 65), (15.5, 48), (10, 52), (8, 56), (5, 54), (5, 46), (8, 38), (9, 31), (14, 27), (17, 20),
          (21, 18), (24, 17), (20, 11), (20.4, 4)]
AXE = Path(__file__).parent / "axe.png"     # see axe.txt; the socket of the axe is at 222, 213


@functools.lru_cache(maxsize=None)
def real_axe(tall=0.62, closer=72, bevel=0.7):
    """The steel and the wood of the photographed axe at Z times 1/10 of its size. The crescents are moved to the
    haft and shortened: a heavy dwarven head. bevel: brightness of the steel behind the ground edge."""
    im = Image.open(AXE).convert("RGBA"); w, h = im.size
    steel = Image.new("RGBA", (w, 420))
    for box, dx in (((0, 0, 150, 420), closer), ((280, 0, w, 420), -closer - 4)):
        piece = im.crop(box)
        steel.alpha_composite(piece, (box[0] + dx, 0))
    alpha = steel.getchannel("A")
    inner = Image.new("L", steel.size)
    for dx in (-13, 13):  # what is still steel 13 pixels further out lies behind the edge
        side = Image.new("L", steel.size); side.paste(alpha, (dx, 0))
        half = (222, 0, w, 420) if dx < 0 else (0, 0, 222, 420)
        inner.paste(side.crop(half), half)
    rgb = Image.composite(darken(steel, Image.new("L", steel.size, 255), 1 - bevel), steel.convert("RGB"), inner.filter(ImageFilter.GaussianBlur(3)))
    rgb.putalpha(alpha); steel = rgb
    wood = im.copy(); wood.paste((0, 0, 0, 0), (0, 0, 200, h)); wood.paste((0, 0, 0, 0), (244, 0, w, h)); wood.paste((0, 0, 0, 0), (0, 0, w, 180))
    size = lambda i, k: i.resize((round(i.width * Z / 10), round(i.height * k * Z / 10)), Image.Resampling.LANCZOS)
    return size(steel, tall), (22.2, 21.0 * tall), size(wood, 1.0), (22.2, 21.0)


def rune_axeman(rec, figure, scenery, archive, head=(9.8, 15), angle=5.5, scale=0.75, metal=(22, 70, 200), tall=0.62, held=True):
    size = rec.size
    outline = polygon(size, DWARF).resize(size, Image.Resampling.BOX)
    base = Image.composite(rec.convert("RGB"), ORIGINAL[0].convert("RGB"), outline)   # the scenery keeps its own colours
    steel, middle, wood, socket = real_axe(tall)
    opt = dict(size=size, at=head, scale=scale, angle=angle)
    steel = relight(place(steel, pivot=middle, **opt), metal, (146, 154, 172), 0.4)
    wood = layered(place(wood, pivot=(socket[0], socket[1] - 24), **opt), place(wood, pivot=socket, **opt))  # as long as the arm needs
    wood = relight(wood, (26, 66, 126), (150, 104, 62), 0.5)
    if held:  # in his right fist; the old weapon there goes, the dark ground beside it continues
        fist = polygon(size, [(5.2, 46.5), (8, 46), (9.6, 48), (9.4, 52), (7.6, 55), (5.4, 54)]).resize(size, Image.Resampling.BOX)
        ground = base.crop((9, 53, 15, 61)).resize((8, 24), Image.Resampling.BICUBIC)
        hole = polygon(size, [(-1, 38.5), (2.8, 39), (5.6, 46), (5, 53.5), (9, 57), (8, 63), (4, 62), (2, 54), (-1, 48)]).resize(size, Image.Resampling.BOX)
        patch = base.copy(); patch.paste(ground, (0, 38)); patch.paste(ground.crop((0, 0, 8, 10)), (4, 54))
        base = Image.composite(patch, base, ImageChops.subtract(hole, fist))
        # the haft stands in front of the arm that holds it, behind the fingers and the shoulder guard
        guard = polygon(size, [(15.5, 31), (17, 20), (21, 17), (30, 17), (30, 64), (15.5, 64)]).resize(size, Image.Resampling.BOX)
        outline = ImageChops.lighter(guard, fist)
    axe = layered(steel, wood)
    MASK[0] = ImageChops.lighter(polygon(size, CUTOUT).resize(size, Image.Resampling.BOX), axe.getchannel("A"))
    return behind(base, axe, outline)


def stag_antlers(archive, deer="lvl5"):
    """The antlers of the town's stag, at Z times the size of its portrait. What differs from the empty scenery is the stag."""
    stag = archive(f"sprites/ruins/creatures/portrait/{deer}.png")
    horn = ImageChops.multiply(halfdiff(stag, SCENERY[0]), polygon(stag.size, ANTLERS[deer]).resize(stag.size, Image.Resampling.BOX))
    return cut(stag, horn)


SCENERY = [None]      # portrait background of the town being drawn


def raging_kelpie(rec, figure, scenery, archive, down=10, right=2, scale=0.82, at=(20, 11), angle=2, front=26):
    painted = units.Picture(rec, figure); units.paint_mane(units.Picture(ORIGINAL[0], figure), painted)
    size = rec.size
    moved = scenery.convert("RGB").copy(); moved.paste(painted.result().convert("RGB"), (right, down), figure)
    mask = Image.new("L", size); mask.paste(figure, (right, down)); mask0 = mask
    element = place(stag_antlers(archive), size, (25, 24), (at[0] + right, at[1] + down), scale, angle, True)
    # the near antler rises in front of the mane, the root of both sits under the forelock
    mask = ImageChops.multiply(mask, polygon(size, [(-1, -1), (front, -1), (front, down + 14), (59, down + 14), (59, 65), (-1, 65)]).resize(size, Image.Resampling.BOX))
    MASK[0] = ImageChops.lighter(mask0, element.getchannel("A"))
    return behind(moved, element, mask)


ANTLERS = {"lvl5": [(0, 0), (58, 0), (58, 12), (34, 27), (29, 26), (26, 24), (20, 24), (17, 22), (0, 22)]}
ORIGINAL = [None]


def penitent_knight(rec, figure, scenery, archive, at=(38.2, 41), scale=0.9, angle=-44):
    source = units.h3("artifact.def")[38]
    size = rec.size
    sword = place(cut(source.convert("RGB"), source.getchannel("A").resize((source.width * Z, source.height * Z), 0)),
                  size, (29.5, 18.5), at, scale, angle)
    grip = polygon(size, [(0, 38.5), (58, 38.5), (58, 64), (0, 64)]).resize(size, Image.Resampling.BOX)
    sword.putalpha(ImageChops.multiply(sword.getchannel("A"), grip))
    base = rec.convert("RGB"); px = base.load()
    for y in range(39, 64):  # the blade under the flames is hot metal, not white
        for x in range(30, 47):
            if luma(px[x, y]) > 130 or 34 <= x <= 41 and y > 42:
                px[x, y] = units.RAMPS["fire"](min(1, luma(px[x, y]) / 255 * 0.55))
    light = sword.getchannel("A").filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.5)))
    warm = ImageChops.add(ImageChops.multiply(base, Image.new("RGB", size, (255, 190, 120))),
                          ImageChops.multiply(base, Image.new("RGB", size, (150, 70, 10))))
    base = Image.composite(warm, base, light)
    base.paste(sword.convert("RGB"), (0, 0), sword.getchannel("A")); MASK[0] = figure
    return base


# --------------------------------------------------------------------------------- 32x32 pictures
def reduced(large, mask, box):
    """The small picture out of the large one: only the figure, as the game's small icons have no scenery."""
    big = large.convert("RGBA"); big.putalpha(mask)
    im = big.convert("RGBa").crop(box).resize((32, 32), Image.Resampling.LANCZOS).convert("RGBA")
    alpha = im.getchannel("A"); im = im.filter(ImageFilter.UnsharpMask(0.8, 90, 0)); im.putalpha(alpha)
    return outlined(im)


def outlined(im):
    """A hard edge with a black line round it, as on the game's small icons."""
    alpha = im.getchannel("A").point(lambda v: 255 if v > 105 else 0)
    rgb = im.convert("RGB"); rgb.putalpha(alpha)
    out = Image.new("RGBA", im.size); px, q = alpha.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            if not px[x, y] and any(0 <= x + i < im.width and 0 <= y + j < im.height and px[x + i, y + j]
                                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                q[x, y] = (6, 6, 8, 255)
    out.alpha_composite(rgb)
    return out


# the part of the large portrait (58 x 64) shown on the small one
SMALL = {"runeAxeman": (0, 0, 50, 50), "ragingKelpie": (1, 1, 51, 51), "penitentKnight": (5, 12, 57, 64)}
LIGHT = {}        # how much brighter the small picture is than the large one, where that is too dark to read
MASK = [None]     # what is not scenery on the last large picture
LARGE = {"runeAxeman": rune_axeman, "ragingKelpie": raging_kelpie, "penitentKnight": penitent_knight}


def decorate(alt_id, original, recoloured, scenery, picture):
    """original, recoloured: the large portrait before and after recolouring; scenery: the town's portrait
    background; picture(name) opens a picture of the same town.
    Returns the large and the small portrait with the added element."""
    diff = ImageChops.difference(original.convert("RGB"), scenery)
    figure = Image.new("L", original.size)
    figure.putdata([255 if max(p) > 10 else 0 for p in diff.getdata()])
    figure = figure.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MedianFilter(3))
    ORIGINAL[0], SCENERY[0] = original, scenery
    large = LARGE[alt_id](recoloured, figure, scenery, picture).convert("RGB")
    small = ImageEnhance.Brightness(large).enhance(LIGHT.get(alt_id, 1))
    return large, reduced(small, MASK[0], SMALL[alt_id])
