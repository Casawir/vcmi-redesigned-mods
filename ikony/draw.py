"""Tools that turn game sprites and photos into icons in the manner of the game's artifacts."""
import bisect
import colorsys
import functools
import math
import random
from collections import Counter, deque
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import game

PHOTOS = Path(__file__).resolve().parent / "zdjecia"
LARGE, MEDIUM, SMALL = (82, 93), (44, 44), (32, 32)
SILVER, BLUE = (.93, .97, 1.06), (.55, .80, 1.12)


def empty(size=LARGE):
    return Image.new("RGBA", size)


def resized(im, size):
    """scaled without a dark or light rim along the transparent edge"""
    return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def fitted(im, size):
    im = im.convert("RGBa")
    im.thumbnail((size, size), Image.LANCZOS)
    return im.convert("RGBA")


def turned(im, angle):
    return im.convert("RGBa").rotate(angle, Image.BICUBIC, expand=True).convert("RGBA")


def cropped(im):
    return im.crop(im.getbbox())


def solid(alpha, threshold=110):
    return alpha.point(lambda v: 255 if v > threshold else 0)


def boosted(im, k):
    im.putalpha(im.getchannel("A").point(lambda v: min(255, int(v * k))))
    return im


def layer(im, x, y, size=LARGE):
    """the picture alone on an empty canvas, centred at x, y"""
    out = empty(size)
    out.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)
    return out


def over(im, *tops):
    for top in tops:
        im.alpha_composite(top)
    return im


# --- the look of the game's artifacts: how bright and colourful they are, and in which colours ---

def hsv(im, alpha):
    return [colorsys.rgb_to_hsv(r / 255, g / 255, b / 255) for r, g, b, a in im.getdata() if a > alpha]


@functools.lru_cache(maxsize=None)
def artifacts():
    """-> (sorted saturations, sorted brightnesses, palette)"""
    art = game.frames("Artifact")
    pixels = [p for im in art[6:141] for p in hsv(im, 200)]
    colours = Image.new("RGB", (len(art) * 44, 44))
    for i, im in enumerate(art[6:141]):
        colours.paste(im.convert("RGB"), (i * 44, 0))
    return sorted(p[1] for p in pixels), sorted(p[2] for p in pixels), colours.quantize(255)


def in_game_colours(rgb, dither=True):
    mode = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    return rgb.quantize(palette=artifacts()[2], dither=mode).convert("RGBA")


def towards_artifacts(im, alpha):
    """saturation and brightness moved half way to the artifacts', so that the object keeps its own shading"""
    ref_s, ref_v, _ = artifacts()
    mine = hsv(im, alpha)
    own_s, own_v = sorted(p[1] for p in mine), sorted(p[2] for p in mine)

    def match(value, own, ref):
        return ref[min(len(ref) - 1, bisect.bisect_left(own, value) * len(ref) // len(own))]

    out = []
    for r, g, b, a in im.getdata():
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        s, v = (s + match(s, own_s, ref_s)) / 2, (v + match(v, own_v, ref_v)) / 2
        out.append((*(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v)), a))
    im.putdata(out)
    return im


# --- the leather behind the icons ---

def _empty_leather(name):
    """the leather without a picture: for every pixel the colour most of the game's icons share there"""
    icons = [f.convert("RGB") for f in game.frames(name)[3:]]
    w, h = icons[0].size
    data = [f.load() for f in icons]
    out = Image.new("RGB", (w, h))
    p, holes = out.load(), []
    for y in range(h):
        for x in range(w):
            seen = Counter(q[x, y] for q in data if max(q[x, y]) > 28 and q[x, y][0] >= q[x, y][1] >= q[x, y][2])
            colour, count = seen.most_common(1)[0] if seen else ((60, 36, 16), 0)
            p[x, y] = colour
            if count < 3 or colour[0] > 130:
                holes.append((x, y))
    margin, unfilled = max(4, w // 12), set(holes)
    for x, y in holes:                  # covered in every icon: taken from the edge
        near = margin + (x * 7 + y * 3) % margin
        if (near, y) not in holes:
            p[x, y] = p[near if x < w / 2 else w - 1 - near, y]
        else:
            p[x, y] = p[margin // 2 + 1, y]
    for _ in range(3):
        blurred = out.filter(ImageFilter.MedianFilter(9 if w > 50 else 5)).load()
        for y in range(2, h - 1):
            for x in range(2, w - 1):
                far = sum(abs(a - b) for a, b in zip(p[x, y], blurred[x, y])) > (48 if w > 50 else 30)
                if far or (x, y) in unfilled:
                    p[x, y] = blurred[x, y]
        unfilled = ()
    grain = random.Random(5)
    for x, y in holes:
        e = grain.randint(-5, 5)
        p[x, y] = tuple(max(0, c + e) for c in p[x, y])
    return out


@functools.lru_cache(maxsize=None)
def leather(size):
    return _empty_leather({LARGE: "SECSK82", MEDIUM: "SECSKILL", SMALL: "SECSK32"}[size])


def on_leather(art, size, fit=None):
    """the finished icon: the art on leather, with the soft shadow of the game's icons"""
    out = leather(size).convert("RGBA")
    w, h = size
    if fit:
        art = fitted(cropped(art), fit).filter(ImageFilter.UnsharpMask(radius=0.8, percent=90))
        full = empty(size)
        full.paste(art, ((w - art.width) // 2, (h - art.height) // 2))
        art = full
    shadow = Image.new("L", size)
    shadow.paste(art.getchannel("A"), (max(1, w // 27), max(1, w // 27)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(w / 45)).point(lambda v: int(v * .75))
    dark = Image.new("RGBA", size, (8, 3, 0, 255))
    dark.putalpha(shadow)
    return over(out, dark, art).convert("RGB")


def compose(*layers, sharp=80):
    """layers (object, centre x, centre y), back to front, on the canvas of a large icon; outlined, in game colours"""
    top = empty()
    for im, x, y in layers:
        one = empty()
        one.paste(im, (int(x - im.width / 2), int(y - im.height / 2)))
        rim = empty()
        rim.paste((20, 8, 0, 255), mask=solid(one.getchannel("A")).filter(ImageFilter.MaxFilter(3)))
        over(top, rim, one)
    body = in_game_colours(top.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1, percent=sharp)))
    body.putalpha(solid(top.getchannel("A")))
    return body


# --- objects cut out of photos and sprites ---

def largest(mask):
    """the largest connected part of a mask"""
    w, h = mask.size
    on = bytearray(1 if v else 0 for v in mask.getdata())
    best = []
    for start in range(w * h):
        if not on[start]:
            continue
        on[start] = 0
        part, todo = [], [start]
        while todo:
            i = todo.pop()
            part.append(i)
            x = i % w
            for j in (i - 1 if x else -1, i + 1 if x < w - 1 else -1, i - w, i + w):
                if 0 <= j < w * h and on[j]:
                    on[j] = 0
                    todo.append(j)
        if len(part) > len(best):
            best = part
    res = bytearray(w * h)
    for i in best:
        res[i] = 255
    return Image.frombytes("L", (w, h), bytes(res))


def background(im, step):
    """the plain background of a photo, flooded from its edges"""
    w, h = im.size
    px = im.filter(ImageFilter.GaussianBlur(0.8)).load()
    bg = bytearray(w * h)
    todo = deque((x, y) for x in range(w) for y in range(h) if x in (0, w - 1) or y in (0, h - 1))
    for x, y in todo:
        bg[y * w + x] = 1
    while todo:
        x, y = todo.popleft()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < w and 0 <= b < h and not bg[b * w + a] and \
                    sum(abs(p - q) for p, q in zip(px[x, y], px[a, b])) <= step:
                bg[b * w + a] = 1
                todo.append((a, b))
    return Image.frombytes("L", (w, h), bytes(0 if v else 255 for v in bg))


def photo(name, size):
    im = Image.open(PHOTOS / f"{name}.jpg").convert("RGB")
    im.thumbnail((size, size))
    return im.crop((4, 4, im.width - 4, im.height - 4))


@functools.lru_cache(maxsize=None)
def cutout(name, step):
    """the object of a photo without its plain background"""
    im = photo(name, 500)
    mask = largest(background(im, step).filter(ImageFilter.MinFilter(3)))
    im = im.convert("RGBA")
    im.putalpha(mask)
    return im.crop(mask.getbbox())


def place(im, size, turn=0):
    """a photographed object turned and scaled to `size`, its colours moved towards the artifacts'"""
    if turn:
        im = turned(im, turn)
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
    return towards_artifacts(fitted(im, size), 100)


def without_selection(im):
    """a battle sprite without its shadow and its yellow or violet outline"""
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = p[x, y]
            yellow = r > 215 and g > 215 and b < 90
            violet = r > 200 and b > 200 and g < 90 or r > 90 and b > 90 and g < 40 and abs(r - b) < 60
            green = g > 200 and r < 90
            if a < 255 or yellow or violet or green or r > 70 and b > 70 and g < .62 * min(r, b):
                p[x, y] = (0, 0, 0, 0)
    return im


def soldier(name, group, index):
    """a creature of the game alone"""
    im = without_selection(game.frame(name, index, group))
    im.putalpha(largest(solid(im.getchannel("A"), 200)))
    return cropped(im)


def machine(name, size):
    im = cropped(without_selection(game.frame(name)))
    k = size / max(im.size)
    return resized(im, (round(im.width * k), round(im.height * k)))


def artifact(index):
    return cropped(game.frame("Artifact", index))


def effect(name, index, width, boost=1.4):
    """a frame of a spell effect of the game"""
    im = cropped(game.frame(name, index)).convert("RGBa")
    im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS).convert("RGBA")
    return boosted(im, boost)


def lightning(start, end, seed, width):
    """the thin end of the game's lightning bolt, laid from one point to the other"""
    im = game.frame("C03SPA0")
    im = cropped(im.crop((0, 300 + seed % 4 * 12, im.width, 486)))
    (x0, y0), (x1, y1) = start, end
    n = int(math.hypot(x1 - x0, y1 - y0))
    if seed % 2:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im = im.convert("RGBa").resize((max(9, int(im.width * (n / im.height) ** .75 * width / 34)), n), Image.LANCZOS)
    tapered = Image.new("RGBa", im.size)
    for y in range(n):
        w = max(4, int(im.width * (1 - .45 * y / n)))
        tapered.paste(im.crop((0, y, im.width, y + 1)).resize((w, 1), Image.BILINEAR), ((im.width - w) // 2, y))
    im = tapered.rotate(math.degrees(math.atan2(x1 - x0, y1 - y0)), Image.BICUBIC, expand=True).convert("RGBA")
    sharp = im.convert("RGB").filter(ImageFilter.UnsharpMask(1, 160))
    im = Image.merge("RGBA", [*sharp.split(), im.getchannel("A").point(lambda v: min(255, int(v * 1.3)))])
    return layer(im, (x0 + x1) / 2, (y0 + y1) / 2)


def smoke(size, hue=.80, seed=4):
    """a violet cloud"""
    rnd = random.Random(seed)
    w, h = size
    noise, amp, total = [0.0] * (w * h), 1, 0
    for n in (4, 8, 16, 32):
        im = Image.new("L", (n, n))
        im.putdata([rnd.randint(0, 255) for _ in range(n * n)])
        noise = [a + amp * v for a, v in zip(noise, im.resize((w, h), Image.BICUBIC).getdata())]
        total += amp * 255
        amp *= .55
    out = Image.new("RGBA", (w, h))
    p = out.load()
    for y in range(h):
        for x in range(w):
            n = noise[y * w + x] / total
            u, v = (x - w / 2) / (w * .5), (y - h / 2) / (h * .5)
            m = 1.42 - math.sqrt(u * u + v * v) * 1.30 + (n - .5) * 1.5
            if m <= .16:
                continue
            t = min(1, max(0, (n - .30) * 2.1))
            c = colorsys.hsv_to_rgb(hue - .05 * t, .78 - .42 * t, .12 + .62 * t)
            p[x, y] = tuple(int(q * 255) for q in c) + (255 if m > .42 else int(255 * (m - .16) / .26),)
    return out


# --- metal pieces drawn as solids lit from the upper left ---

@functools.lru_cache(maxsize=None)
def engraving(size):
    """the light and dark of the engraved shield in the photo, as numbers around 0"""
    im = Image.open(PHOTOS / "shield_24688.jpg").convert("RGB")
    im = im.crop((int(.22 * im.width), int(.22 * im.height), int(.78 * im.width), int(.78 * im.height)))
    im = im.convert("RGBA").convert("L").resize((size, size), Image.LANCZOS)
    a, b = im.load(), im.filter(ImageFilter.GaussianBlur(size / 9)).load()
    return [[(a[x, y] - b[x, y]) / 255 for x in range(size)] for y in range(size)]


def crescent(r, cut, off, turn, tone=SILVER, engraved=.6):
    """a crescent moon cast in metal"""
    k = 5
    n = int(2 * r * k)
    out = Image.new("RGBA", (n, n))
    p, tex, half, a = out.load(), engraving(n), n / 2, math.radians(turn)
    cx, cy = off * math.cos(a), off * math.sin(a)
    for y in range(n):
        for x in range(n):
            u, v = (x - half) / half, (y - half) / half
            h1, h2 = math.hypot(u, v) + 1e-6, math.hypot(u - cx, v - cy) + 1e-6
            d1, d2 = 1 - h1, h2 - cut
            if d1 < 0 or d2 < 0:
                continue
            f = d1 / (d1 + d2 + 1e-6)
            g = (u / h1, v / h1) if f < .5 else (-(u - cx) / h2, -(v - cy) / h2)
            s = abs(math.cos(math.pi * f))
            nz = math.sqrt(max(0, 1 - s * s * .9))
            light = -.55 * g[0] * s - .65 * g[1] * s + .55 * nz
            shade = .34 + .70 * max(0, light) + .10 * max(0, -light) * .8 + tex[y][x] * 1.5 * engraved * (.4 + .6 * nz)
            shine = max(0, light - .80) * 2.2
            if min(d1, d2) < .035:
                shade *= .72
            p[x, y] = tuple(int(max(0, min(255, 255 * (shade * t + shine)))) for t in tone) + (255,)
    return resized(out, (int(2 * r), int(2 * r)))


def star(size, tone=BLUE):
    """a bevelled four-pointed star"""
    k = 6
    n = size * k
    out = Image.new("RGBA", (n, n))
    d, c = ImageDraw.Draw(out), n / 2
    points = []
    for i in range(8):
        r = c if i % 2 == 0 else c * .30
        points.append((c + r * math.sin(math.pi * i / 4), c - r * math.cos(math.pi * i / 4)))
    for a, b in zip(points, points[1:] + points[:1]):
        mx, my = (a[0] + b[0]) / 2 - c, (a[1] + b[1]) / 2 - c
        light = .72 + .28 * (-.6 * mx - .75 * my) / math.hypot(mx, my)
        d.polygon([(c, c), a, b], fill=tuple(min(255, int(255 * light * t)) for t in tone) + (255,))
    return out.resize((size, size), Image.LANCZOS)


def broken(im, turn, seed):
    """the picture cut along a jagged line into an upper and a lower part, turned apart"""
    rnd = random.Random(seed)
    w, h = im.size
    line = [(w * i / 9, h / 2 + rnd.uniform(-1, 1) * h * .05 + (2.5 if i % 2 else -2.5)) for i in range(10)]
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).polygon([(0, 0)] + line + [(w, 0)], fill=255)
    parts = []
    for part, angle in ((mask, turn), (ImageChops.invert(mask), -turn)):
        one = im.copy()
        one.putalpha(ImageChops.multiply(im.getchannel("A"), part))
        parts.append(turned(cropped(one), angle))
    return parts
