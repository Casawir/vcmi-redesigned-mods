"""Parts cut out of the game's own creature and artifact pictures: horns, wings, feathers, flames.

Each function returns (RGBA picture, pivot): the pivot is the point of the picture that is fixed to the unit."""
import functools

from PIL import Image

from . import defio
from . import lod
from .engine import luma, parts_of


@functools.lru_cache(maxsize=None)
def sheet(name):
    return defio.read_def(lod.read(name))


@functools.lru_cache(maxsize=None)
def pose(name, group, number):
    """One picture of a game DEF as RGBA, without its shadow and outline."""
    d = sheet(name)
    w, h, px = d["frames"][dict(d["groups"])[group][number][1]]
    im = Image.new("RGBA", (w, h))
    im.putdata([(*d["palette"][i], 255) if i > 7 else (0, 0, 0, 0) for i in px])
    return im


def cut(im, box, keep=lambda x, y, c: True):
    out = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            c = im.getpixel((x, y))
            if c[3] and keep(x, y, c):
                out.putpixel((x - box[0], y - box[1]), c)
    return out


def whole(im):
    """The picture without the crumbs that a cut by colour leaves: only its largest connected part."""
    kept = parts_of((x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))[3])[0]
    out = Image.new("RGBA", im.size)
    for p in kept:
        out.putpixel(p, im.getpixel(p))
    return out


def flip(piece):
    im, (x, y) = piece
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (im.width - x, y)


def tinted(piece, colour, amount=1.0):
    """The same light and dark in another material."""
    im, pivot = piece
    k = [v / max(1, luma(colour)) for v in colour]
    out = Image.new("RGBA", im.size)
    out.putdata([(*(int(min(255, v * (1 - amount) + luma(p) * q * amount)) for v, q in zip(p, k)), p[3]) for p in im.getdata()])
    return out, pivot


bone = lambda x, y, c: c[0] < c[1] * 1.45 and luma(c) > 45        # not the devil's red skin


@functools.lru_cache(maxsize=None)
def bull_horns():
    """Both horns of the Arch Devil."""
    horns = cut(pose("cadevl.def", 2, 0), (174, 149, 205, 171),
                lambda x, y, c: bone(x, y, c) and (x < 192 and y < 169 and not (x > 184 and y > 165) or x >= 190 and y < 166))
    return horns, (17, 20)


@functools.lru_cache(maxsize=None)
def ram_horn():
    """The curled horn of the Devil."""
    return whole(cut(pose("cdevil.def", 2, 0), (178, 157, 202, 182), lambda x, y, c: bone(x, y, c) or luma(c) < 30 and x < 188 and y < 166)), (15, 6)


@functools.lru_cache(maxsize=None)
def wing():
    """The folded wing of the Archangel, its joint at the top."""
    return whole(cut(pose("crangl.def", 2, 0), (184, 177, 217, 254),
                     lambda x, y, c: c[0] < c[2] * 1.12 and not (x > 205 and y > 226))), (27, 14)


@functools.lru_cache(maxsize=None)
def spread_wing():
    """The outstretched wing of artifact 72, its root at the lower left."""
    im = pose("artifact.def", 0, 72)
    return cut(im, (13, 3, 43, 33), lambda x, y, c: c[0] < c[2] * 1.5 + 12), (4, 24)


@functools.lru_cache(maxsize=None)
def feather():
    """The feather of the winged boots, artifact 90, upright, root at the bottom."""
    im = pose("artifact.def", 0, 90)
    one = cut(im, (27, 1, 44, 22), lambda x, y, c: x - 27 >= (y - 12) * 0.4 and x + y > 38 and x - 27 < 22 - (y - 1) * 0.55 - 2 * (y > 14))
    one = one.resize((68, 84), 0).rotate(32, Image.Resampling.BICUBIC, expand=True)
    one.paste((0, 0, 0, 0), (0, 50, 37, 108))         # a piece of the boot
    return one, (59, 97)      # four times the size


@functools.lru_cache(maxsize=None)
def plume():
    """The plume of the Admiral's Hat, artifact 136: its root at the lower right, the tip hanging to the left."""
    im = pose("artifact.def", 0, 136)
    return cut(im, (17, 9, 36, 27), lambda x, y, c: c[0] > c[2] * 2 and c[0] > c[1] * 1.6 and not (y > 19 and x < 28)), (15, 17)


@functools.lru_cache(maxsize=None)
def fronds(x0, x1):
    """Large leaves of the swamp plants."""
    return cut(pose("avlswp30.def", 0, 0), (x0, 0, x1, 31), lambda x, y, c: luma(c) > 14), ((x1 - x0) / 2, 26)
