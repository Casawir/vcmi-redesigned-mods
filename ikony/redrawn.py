"""Nimbleness and Impact, cut out of the icons of New Skills Pack and made readable at 32 x 32.

LOOK chooses one of three looks for each skill:
- nimbleness: A on the leather of the game, B in front of a pale cloud, C on the parchment of the game's maps
- impact: A in its own colours, B a blue shield, C a red shield
"""
import colorsys
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import game
from draw import LARGE, MEDIUM, SMALL, empty, in_game_colours, leather, on_leather, over, resized, solid

LOOK = {"nimbleness": "A", "impact": "A"}
BIRD = [(54, 11), (60, 11), (63.5, 24), (63, 39), (58, 48), (57, 50), (60, 53), (61, 58), (57, 62), (53, 63), (53, 67), (48, 71.5),
        (42, 70), (35, 78), (27, 85), (23, 85), (23, 78), (28, 70), (32, 66), (20, 71), (6, 82.5), (4, 80), (15, 67), (4, 63),
        (4, 59), (20, 59), (28, 54), (33, 53), (35, 46), (43, 39), (49, 32), (54, 24)]
SHIELD = [(8, 52), (8.5, 47), (10, 42), (13, 37), (17, 32), (22, 29), (26, 28), (32, 28), (32, 23), (35, 20.5), (40, 19), (47, 19), (50, 21), (51, 26),
          (55, 30), (73, 13), (76.5, 12.5), (78, 14), (77.5, 16.5), (72, 21), (57.5, 35), (60, 43), (62, 47), (64, 52), (65, 57), (65, 64), (63, 71),
          (59, 77), (54, 82), (48, 85.5), (42, 87), (32, 87), (25, 82), (19, 77), (14, 71), (10, 63)]
# of the third level: where the leather shows through the broken shield, and the two splinters beside it
GAP = [(27, 60), (33, 62), (33, 68), (35, 73), (36.5, 79), (31, 79), (31, 89), (26, 83), (28.5, 74), (21, 70.5), (25, 68)]
SPLINTERS = [[(62.5, 80), (68, 74), (74.5, 72.5), (71, 80)], [(53, 85), (58, 84.5), (57.5, 88), (54.5, 88.5)]]


def outline(points, times=8):
    mask = Image.new("L", (LARGE[0] * times, LARGE[1] * times))
    ImageDraw.Draw(mask).polygon([(x * times, y * times) for x, y in points], fill=255)
    return mask.resize(LARGE, Image.BOX)


def hsv(c):
    return colorsys.rgb_to_hsv(*(v / 255 for v in c[:3]))


def repaint(im, colour):
    """every pixel through colour(h, s, v) -> (h, s, v)"""
    memo = {}
    def new(p):
        if p not in memo:
            memo[p] = tuple(round(255 * max(0, min(1, v))) for v in colorsys.hsv_to_rgb(*colour(*hsv(p)))) + (p[3],)
        return memo[p]
    out = im.copy()
    out.putdata([new(p) if p[3] else p for p in im.getdata()])
    return out


# ---------------------------------------------------------------------------------------- the swallow
@functools.lru_cache(maxsize=None)
def _bird(source, deep):
    im = source("nimbleness-large-1").convert("RGBA")
    ground, inside = on_leather(empty(), LARGE).load(), outline(BIRD)
    px, a, alpha = im.load(), inside.load(), Image.new("L", LARGE)
    for y in range(LARGE[1]):
        for x in range(LARGE[0]):
            h, s, v = hsv(px[x, y])
            brown = .02 < h < .12 and .42 < s and v < .5
            near = sum(abs(p - q) for p, q in zip(px[x, y], ground[x, y])) < 34
            if a[x, y] > 100 and not brown and not near:
                alpha.putpixel((x, y), 255)
    # the closed holes inside the wings come back, the crumbs outside go
    from draw import largest
    alpha = alpha.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    im.putalpha(largest(ImageChops.multiply(alpha, inside)))
    # lighter feathers: the dark blue becomes the blue of the game's cloth, the belly almost white
    def light(h, s, v):
        if .5 < h < .78:
            return .60, min(1, s * 1.25 + .16), min(1, v ** .85 * 1.08) if deep else min(1, .10 + v ** .70 * 1.12)
        if h < .09 and s > .55:
            return h, min(1, s * 1.1), min(1, v * 1.35)
        return (h, s * .55, min(1, .12 + v ** .8 * 1.18)) if v > .45 else (.60, max(s, .28), v * 1.05 if deep else .08 + v * 1.35)
    return repaint(im, light)


@functools.lru_cache(maxsize=None)
def _arrow(source):
    """The upper arrow of the third level, laid level with its head to the right, lighter. -> picture at four times the size"""
    im, k = source("nimbleness-large-3").convert("RGBA"), 4
    ground, strip = on_leather(empty(), LARGE).load(), outline([(2, 38), (9, 36), (43, 15.5), (53, 14), (53, 19), (46, 22), (15, 41), (6, 47), (2, 46)]).load()
    px, alpha = im.load(), Image.new("L", LARGE)
    for y in range(LARGE[1]):
        for x in range(LARGE[0]):
            if strip[x, y] > 100 and sum(abs(p - q) for p, q in zip(px[x, y], ground[x, y])) > 52:
                alpha.putpixel((x, y), 255)
    from draw import largest
    im.putalpha(largest(alpha.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))))
    def light(h, s, v):
        if h < .03 or h > .95:
            return .995, min(1, s * .95), min(1, v * 1.45 + .06)
        return h, s * .85, min(1, .10 + v ** .8 * 1.18)
    im = repaint(im, light).convert("RGBa").resize((LARGE[0] * k, LARGE[1] * k), Image.BICUBIC)
    im = im.rotate(-math.degrees(math.atan2(43 - 17, 51 - 5)), Image.BICUBIC, expand=True).convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox())


def arrow(source, start, end, steel, thick=1.0):
    """The arrow from one point to the other; thick: how much wider than long it is enlarged."""
    im, k = _arrow(source), 4
    if steel:
        im = repaint(im, lambda h, s, v: (.6, .10, min(1, v * 1.08)) if .10 < h < .2 and v > .72 and s > .45 else (h, s, v))
    (x0, y0), (x1, y1) = start, end
    n = math.hypot(x1 - x0, y1 - y0) * k
    im = im.convert("RGBa").resize((round(n), round(im.height * n / im.width * thick)), Image.BICUBIC)
    im = im.rotate(math.degrees(math.atan2(y0 - y1, x1 - x0)), Image.BICUBIC, expand=True)
    big = Image.new("RGBa", (LARGE[0] * k, LARGE[1] * k))
    big.paste(im, (round((x0 + x1) / 2 * k - im.width / 2), round((y0 + y1) / 2 * k - im.height / 2)))
    return big.resize(LARGE, Image.BOX).convert("RGBA")


def swallow(source, level, small, deep):
    """The bird and as many arrows as the level. On the small pictures the arrows are thicker. deep: darker feathers, for a
    pale ground."""
    bird, wide = _bird(source, deep), 1.7 if small else 1.15
    lines = [((3, 40), (46, 13)), ((38, 88), (79, 68)), ((3, 24), (36, 3.5))][:level]
    if small:
        lines = [((1, 44), (43, 12)), ((40, 90), (81, 66)), ((3, 22), (32, 3))][:level]
    art = empty()
    for a, b in lines:
        line = arrow(source, a, b, level < 3, wide)
        art = over(art, rimmed(line))
    return over(art, rimmed(bird))


def rimmed(im, colour=(16, 8, 6)):
    """a dark line round the object, as round every object of the game"""
    alpha = solid(im.getchannel("A"), 90)
    body = in_game_colours(im.convert("RGB").filter(ImageFilter.UnsharpMask(1, 60)), dither=False)
    body.putalpha(alpha)
    out = empty(im.size)
    out.paste((*colour, 255), mask=alpha.filter(ImageFilter.MaxFilter(3)))
    return over(out, body)


# ---------------------------------------------------------------------------------------- the grounds
def cloud(size, seed=11):
    """a pale cloud on the leather, as behind the scrolls of the game's schools of magic"""
    rnd, (w, h) = random.Random(seed), size
    noise, amp, total = [0.0] * (w * h), 1, 0
    for n in (3, 6, 12, 24):
        im = Image.new("L", (n, n))
        im.putdata([rnd.randint(0, 255) for _ in range(n * n)])
        noise = [a + amp * v for a, v in zip(noise, im.resize((w, h), Image.BICUBIC).getdata())]
        total, amp = total + amp * 255, amp * .6
    out = Image.new("RGBA", size)
    px = out.load()
    for y in range(h):
        for x in range(w):
            n = noise[y * w + x] / total
            u, v = abs(x - w / 2 + .5) / (w / 2), abs(y - h / 2 + .5) / (h / 2)
            m = 1.32 - (u ** 4 + v ** 4) ** .25 * 1.25 + (n - .5) * 1.1
            if m > .12:
                t = max(0, min(1, (n - .30) * 2.5))
                c = [a + (b - a) * t for a, b in zip((104, 146, 200), (238, 246, 255))]
                px[x, y] = (*(int(q) for q in c), 255 if m > .30 else int(255 * (m - .12) / .18))
    return out


def parchment(size):
    """The parchment of the game's Scouting and Logistics without what is drawn on it: what is light in either of them, the rest
    filled from around it."""
    name = {LARGE: "SECSK82", MEDIUM: "SECSKILL", SMALL: "SECSK32"}[size]
    back = leather(size).convert("RGB")
    sheet = game.frames(name)[3 + 3 * 3].convert("RGB")
    w, h = size
    px = sheet.load()
    good = {(x, y) for y in range(h) for x in range(w) if (c := hsv(px[x, y]))[2] > .80 and .07 < c[0] < .17 and .12 < c[1] < .5}
    from draw import largest
    # the sheet: everything the light rim encloses
    around = Image.new("L", (w + 2, h + 2), 0)
    for x, y in good:
        around.putpixel((x + 1, y + 1), 255)
    around = around.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    ImageDraw.floodfill(around, (0, 0), 128)
    inside = around.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255)
    rnd, tone = random.Random(3), sorted(px[p] for p in good)
    base = Image.new("RGB", size, tone[len(tone) // 2])
    fine = Image.new("L", (w // 5, h // 5))
    fine.putdata([rnd.randint(0, 255) for _ in range(fine.width * fine.height)])
    fine = fine.resize(size, Image.BICUBIC).load()
    q = base.load()
    for y in range(h):
        for x in range(w):
            k = .86 + .15 * fine[x, y] / 255 + rnd.uniform(-.015, .015)
            c = px[x, y] if (x, y) in good and min(x, y, w - 1 - x, h - 1 - y) < w * .16 else tuple(min(255, int(v * k)) for v in tone[len(tone) * 3 // 5])
            q[x, y] = c
    return Image.composite(base, back, inside)


# ---------------------------------------------------------------------------------------- hammer and shield
def hammer(source, level, look):
    im = source(f"impact-large-{level}").convert("RGBA")
    px, alpha, splinters = im.load(), outline(SHIELD), Image.new("L", LARGE)
    if level == 3:
        for one in SPLINTERS:
            splinters = ImageChops.lighter(splinters, outline(one))
        alpha = ImageChops.lighter(ImageChops.subtract(alpha, outline(GAP)), splinters)
    im.putalpha(alpha.point(lambda v: 255 if v > 127 else 0))
    chips = splinters.load()
    handle = outline([(52, 27), (72, 10), (82, 10), (82, 24), (58, 37)]).load()
    out = empty()
    for y in range(LARGE[1]):
        for x in range(LARGE[0]):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, s, v = hsv((r, g, b))
            wood = .03 < h < .13 and s > .34
            if not wood:                            # iron: lighter and a little blue
                w = min(1, v ** .82 * 1.30)
                h, s, v = .60, .10 + .10 * (1 - w), w if v > .16 else v
            elif handle[x, y] > 127 or look == "A" or chips[x, y] > 127:
                h, s, v = h + .012, s * .82, min(1, v ** .80 * 1.42 if v > .16 else v)
            else:
                v = min(1, v ** .95 * (1.55 if look == "B" else 1.50)) if v > .17 else v * .8
                h, s = (.605, .74 - .5 * max(0, v - .5)) if look == "B" else (.99, .84 - .45 * max(0, v - .5))
            out.putpixel((x, y), tuple(round(255 * c) for c in colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), max(0, min(1, v)))) + (255,))
    return rimmed(out)


# ---------------------------------------------------------------------------------------- the finished icons
def finished(art, size, ground, fit):
    """The art in front of its ground, with the soft shadow and the raised edge of the game's icons."""
    if size == LARGE:
        body = art
    else:
        box = art.getbbox()
        cut = art.crop(box)
        k = fit / max(cut.size)
        cut = resized(cut, (round(cut.width * k), round(cut.height * k))).filter(ImageFilter.UnsharpMask(.7, 80, 0))
        cut.putalpha(cut.getchannel("A").point(lambda v: max(0, min(255, (v - 60) * 2))))
        body = empty(size)
        body.alpha_composite(cut, ((size[0] - cut.width) // 2, (size[1] - cut.height) // 2))
    back = on_leather(empty(size), size).convert("RGBA")
    edge = back.copy()
    if ground:
        over(back, ground.convert("RGBA"))
        rim = Image.new("L", size, 255)
        rim.paste(0, (1, 1, size[0] - 1, size[1] - 1))
        back.paste(edge, mask=rim)
    w = size[0]
    shadow = Image.new("L", size)
    shadow.paste(body.getchannel("A"), (max(1, w // 27), max(1, w // 27)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(w / 45)).point(lambda v: int(v * .7))
    dark = Image.new("RGBA", size, (8, 3, 0, 255))
    dark.putalpha(shadow)
    return over(back, dark, body).convert("RGB")


def icon(skill, size, level, source, look=None):
    look = look or LOOK[skill]
    full = {"large": LARGE, "medium": MEDIUM, "small": SMALL}[size]
    if skill == "impact":
        return finished(hammer(source, level, look), full, None, {"medium": 41, "small": 30}.get(size))
    ground = {"A": lambda s: None, "B": cloud, "C": parchment}[look](full)
    return finished(swallow(source, level, size != "large", look != "A"), full, ground, {"medium": 42, "small": 31}.get(size))
