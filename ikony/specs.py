"""The icons of the hero specializations."""
import math
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import draw
import game
from draw import (MEDIUM, artifact, broken, compose, crescent, cropped, effect, empty, largest, layer, lightning,
                  on_leather, over, resized, soldier, star, turned)


# --- objects of the game on the dark leather of its secondary skills ---

def framed(im):
    """the raised edge of the game's icon over the picture"""
    back = game.frame("SECSKILL")
    for edge in ((0, 0, 44, 1), (0, 43, 44, 44), (0, 0, 1, 44), (43, 0, 44, 44)):
        im.paste(back.crop(edge), edge)
    return im


def piece(index, size, flip=False, tint=False):
    """an artifact of the game, scaled; tinted red on request"""
    im = artifact(index)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if tint:
        alpha = im.getchannel("A")
        _, s, v = im.convert("RGB").convert("HSV").split()
        im = Image.merge("HSV", (Image.new("L", im.size, 0), s.point(lambda p: max(p, 130)),
                                 v.point(lambda p: min(255, p * 5 // 4)))).convert("RGBA")
        im.putalpha(alpha)
    return draw.fitted(im, size)


def on_dark(*layers):
    top = empty(MEDIUM)
    for im, x, y in layers:
        shadow = empty(im.size)
        shadow.paste((0, 0, 0, 170), mask=im.getchannel("A"))
        for one, d in ((shadow, 1), (im, 0)):
            full = empty(MEDIUM)
            full.paste(one, (x - im.width // 2 + d, y - im.height // 2 + d))
            top.alpha_composite(full)
    return framed(over(game.frame("SECSKILL"), top))


def breastplate():
    """the photographed breastplate alone, painted like an artifact"""
    im = draw.photo("breastplate_95845", 400)
    mask = draw.background(im, 9).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(3))
    im = im.convert("RGBA")
    im.putalpha(mask)
    im = draw.towards_artifacts(draw.fitted(im.crop(mask.getbbox()), 40), 200)
    body = draw.in_game_colours(im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1, percent=70)))
    body.putalpha(im.getchannel("A"))
    full = empty(MEDIUM)
    full.alpha_composite(body, ((44 - body.width) // 2, (44 - body.height) // 2))
    rim = empty(MEDIUM)
    rim.paste((20, 8, 0, 190), mask=full.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    rim.alpha_composite(full)
    shadow = empty(MEDIUM)
    shadow.paste((0, 0, 0, 150), mask=rim.getchannel("A"))
    back = game.frame("SECSKILL")
    out = back.copy()
    out.alpha_composite(shadow, (1, 1))
    out.alpha_composite(rim)
    changed = Image.new("L", MEDIUM)
    changed.putdata([0 if a[:3] == b[:3] else 255 for a, b in zip(out.getdata(), back.getdata())])
    out.putalpha(changed)
    inner = empty(MEDIUM)
    inner.paste(out.crop((2, 2, 42, 42)), (2, 2))
    return inner


# --- icons drawn at the size of a large skill icon and scaled down ---

def tile(art):
    return on_leather(art, MEDIUM, 40)


def tile_to_edges(art):
    """nothing is shrunk to fit: the picture runs to the edges of the icon"""
    art = resized(art.crop((0, 5, 82, 87)), MEDIUM).filter(ImageFilter.UnsharpMask(.8, 90))
    return on_leather(art, MEDIUM)


def marshal():
    """the eagle of good morale over the boots of speed"""
    eagle = game.frame("imrl82", 4)
    p, mask = eagle.load(), Image.new("L", eagle.size)
    m = mask.load()
    for y in range(eagle.height):
        for x in range(eagle.width):
            r, g, _, _ = p[x, y]
            if r > 118 and g > 84 or r > 150:         # the gold is brighter than the leather
                m[x, y] = 255
    eagle.putalpha(largest(mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))))
    eagle = cropped(eagle)
    boots = artifact(98)
    return tile(compose((resized(boots, (round(boots.width * 46 / boots.height), 46)), 41, 66),
                        (resized(eagle, (80, round(eagle.height * 80 / eagle.width))), 41, 24), sharp=60))


def counterspell():
    upper, lower = broken(crescent(36, .78, .44, -35), 9, seed=4)
    return tile(compose((upper, 41, 29), (lower, 40, 66), (star(20), 66, 20), (star(16), 70, 46), (star(12), 54, 42),
                        sharp=60))


def _dust(index, w, h):
    """a cloud of a spell effect in the colour of dust"""
    im = resized(effect("C13SPF0", index, w, boost=1.0), (w, h))
    grey = im.convert("L")
    out = Image.merge("RGB", [grey.point(lambda v, t=t: min(255, int(t * (.40 + .72 * v / 255))))
                              for t in (205, 172, 122)]).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def charge():
    """the cavalier of the game with his lance lowered, in a cloud of dust"""
    rider = soldier("CCAVLR", 12, 6)
    alpha = rider.getchannel("A")          # dark brown on dark leather: made lighter, the steel stays grey
    rider = rider.convert("RGB").point(lambda v: int(255 * (v / 255) ** .68))
    rider = ImageEnhance.Color(rider).enhance(1.15).convert("RGBA")
    rider.putalpha(alpha)
    rider = resized(rider, (96, round(rider.height * 96 / rider.width)))
    return tile_to_edges(over(empty(), layer(_dust(7, 44, 34), 13, 68), layer(_dust(4, 30, 20), 40, 75),
                              compose((rider, 41, 46), sharp=70), layer(_dust(4, 34, 20), 22, 76)))


def _lion_shield():
    """the shield of the game's Resistance skill without its leather and its lightning"""
    im = game.frame("SECSK82", 81)
    p, rnd = im.load(), random.Random(3)
    bolt = ((2, 6), (18, 15), (24, 18), (28, 27), (38, 37), (45, 44))

    def distance(x, y):
        best = 99
        for (a, c), (e, f) in zip(bolt, bolt[1:]):
            t = max(0, min(1, ((x - a) * (e - a) + (y - c) * (f - c)) / ((e - a) ** 2 + (f - c) ** 2)))
            best = min(best, math.hypot(x - a - t * (e - a), y - c - t * (f - c)))
        return best

    lit = set()
    for y in range(4, 50):
        for x in range(2, 50):
            d = distance(x, y)
            if d < 3.2 or d < 9 and min(p[x, y][:3]) > 128 and p[x, y][2] >= p[x, y][0]:
                lit.add((x, y))
    while lit:                              # filled from the edge inwards with what stands next to it
        filled = {}
        for x, y in lit:
            near = [p[x + i, y + j] for i in (-1, 0, 1) for j in (-1, 0, 1)
                    if (x + i, y + j) not in lit and 0 <= x + i < 82 and 0 <= y + j < 93]
            if len(near) >= 2:
                filled[x, y] = tuple(sum(c[k] for c in near) // len(near) for k in range(3))
        if not filled:
            break
        for at, c in filled.items():
            e = rnd.randint(-13, 13)
            p[at] = tuple(max(0, v + e) for v in c) + (255,)
        lit -= set(filled)
    outline = ((4, 26), (20, 17), (40, 9), (71, 8), (75, 30), (79, 45), (78, 60), (67, 74), (55, 86), (25, 78),
               (15, 62), (9, 44))
    mask = Image.new("L", (328, 372))
    ImageDraw.Draw(mask).polygon([(x * 4, y * 4) for x, y in outline], fill=255)
    im.putalpha(draw.solid(mask.resize((82, 93), Image.LANCZOS), 127))
    return ImageEnhance.Brightness(cropped(im)).enhance(1.18)


def spellbreaker():
    """lightning that breaks on a shield"""
    shield = _lion_shield()
    shield = resized(cropped(shield), (66, round(shield.height * 66 / shield.width)))
    return tile_to_edges(over(compose((shield, 48, 47), sharp=60), lightning((2, 0), (27, 38), 3, 34),
                              lightning((26, 40), (1, 84), 5, 26), layer(effect("C02SPF0", 7, 30, 1.6), 26, 39)))


# --- icons with their own way of drawing ---

def school_switch():
    """the ball of the game's magic schools with fire, air, water and earth flowing into each other"""
    schools = (47, 50, 53, 56)
    small = [game.frame("SECSKILL", i).convert("RGB") for i in schools]
    large = [game.frame("SECSK82", i).convert("RGB") for i in schools]
    cx, cy, r = 22, 19, 14.6
    # the part of the large icon that shows the element best, and its change of brightness and colour
    parts = (((33, 26, 63, 56), 1.05, 1.0), ((14, 2, 38, 26), 1.75, .55), ((16, 48, 48, 74), 1.5, 1.35),
             ((20, 40, 56, 68), 1.12, 1.75))
    inside = []
    for i, (box, bright, colour) in enumerate(parts):
        t = large[i].crop(box).resize((17, 17), Image.LANCZOS)
        t = ImageEnhance.Color(ImageEnhance.Brightness(t).enhance(bright)).enhance(colour)
        t = t.filter(ImageFilter.UnsharpMask(.8, 90))
        p = t.load()
        if i == 3:                          # grey rock turns brown, so that it does not run into the white of the air
            for y in range(17):
                for x in range(17):
                    c = p[x, y]
                    tone = (.8, 1.12, .7) if c[1] > c[0] + 14 else (.92, .70, .46)
                    p[x, y] = tuple(int(min(255, a * k)) for a, k in zip(c, tone))
        full = Image.new("RGB", MEDIUM)     # past its own quarter the picture goes on mirrored
        q, x0, y0 = full.load(), cx - 17 if i % 2 == 0 else cx, cy - 17 if i < 2 else cy

        def mirrored(k):
            return min(16, max(0, -1 - k if k < 0 else 33 - k if k > 16 else k))

        for y in range(44):
            for x in range(44):
                q[x, y] = p[mirrored(x - x0), mirrored(y - y0)]
        inside.append(q)

    def smooth(t):
        t = min(1, max(0, t))
        return t * t * (3 - 2 * t)

    ball = Image.new("L", (176, 176))
    ImageDraw.Draw(ball).ellipse(((cx - r) * 4, (cy - r) * 4, (cx + r) * 4, (cy + r) * 4), fill=255)
    ball = ball.resize(MEDIUM, Image.LANCZOS).load()
    outside = [im.load() for im in small]
    out = Image.new("RGB", MEDIUM)
    p = out.load()
    for y in range(44):
        for x in range(44):
            ax = x + .5 - cx + 2.5 * math.sin(y * .62 + .6) + .5 * 2.5 * math.sin(y * 1.3)
            ay = y + .5 - cy + 2.5 * math.sin(x * .55 + 1.4) + .5 * 2.5 * math.sin(x * 1.2 + .5)
            right, down = smooth(.5 + ax / 3.5 / 2), smooth(.5 + ay / 3.5 / 2)
            share = [(1 - right) * (1 - down), right * (1 - down), (1 - right) * down, right * down]

            def mix(src):
                k = [share[i] * (.25 + max(src[i][x, y]) / 255) ** .6 for i in range(4)]
                total = sum(k)
                return [sum(k[i] * src[i][x, y][c] for i in range(4)) / total for c in range(3)]

            a, b = mix(outside), mix(inside)
            u, v = (x + .5 - cx) / r, (y + .5 - cy) / r
            nz = math.sqrt(max(0, 1 - (u * u + v * v)))
            light, k = (.55 + .38 * nz + .28 * max(0, -.5 * u - .6 * v)) * 1.08, ball[x, y] / 255
            p[x, y] = tuple(min(255, int(a[c] * (1 - k) + min(255, b[c] * light) * k)) for c in range(3))
    for at, c in (((12, 9), (255, 255, 255)), ((13, 8), (225, 240, 255)), ((14, 8), (190, 215, 240))):
        p[at] = c
    stand, water = Image.new("L", MEDIUM), small[2].load()
    s = stand.load()
    for y in range(24, 44):                 # the gold claws of the stand stay in front of the ball
        for x in range(4, 40):
            a, b, c = water[x, y]
            if a > b + 22 and b > c + 15 and a > 110:
                s[x, y] = 255
    out.paste(small[2], (0, 0), stand)
    return out


def maneuver():
    """a swordsman between two arrows that go round him"""
    red, k = (150, 18, 12), 4
    sheet = Image.open(draw.PHOTOS / "binding_452678.jpg").convert("RGB")      # a sheet of parchment
    w, h = sheet.size
    sheet = sheet.crop((int(.16 * w), int(.12 * h), int(.84 * w), int(.88 * h))).convert("RGBA")
    sheet = sheet.resize((76 * k, 82 * k)).convert("RGB")
    w, h = sheet.size
    p, rnd = sheet.load(), random.Random(3)
    for y in range(h):
        for x in range(w):
            edge = min(x, y, w - x, h - y) / 4
            light = .70 + .42 * max(p[x, y]) / 255 - .05 * max(0, 4 - edge)
            p[x, y] = tuple(min(255, int(c * light)) for c in (238, 216, 160))
    sheet = sheet.convert("RGBA")
    ragged = [(w * i / 20, rnd.uniform(0, 6)) for i in range(20)]
    ragged += [(w - rnd.uniform(0, 6), h * i / 20) for i in range(20)]
    ragged += [(w - w * i / 20, h - rnd.uniform(0, 6)) for i in range(20)]
    ragged += [(rnd.uniform(0, 6), h - h * i / 20) for i in range(20)]
    mask = Image.new("L", sheet.size)
    ImageDraw.Draw(mask).polygon(ragged, fill=255)
    sheet.putalpha(mask)
    d = ImageDraw.Draw(sheet)
    a, b, c = (22, 74), (-8, 48), (15, 34)
    left = [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i] for i in (0, 1))
            for t in (j / 30 for j in range(31))]
    for line in (left, [(76 - x, y) for x, y in left]):
        line = [(x * k, y * k) for x, y in line]
        d.line(line, fill=red, width=24, joint="curve")
        (x, y), (x0, y0) = line[0], line[-4]
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=red)
        x, y = line[-1]
        turn = math.atan2(y - y0, x - x0)
        d.polygon([(x + 44 * math.cos(turn), y + 44 * math.sin(turn))] +
                  [(x + 34 * math.cos(turn + e), y + 34 * math.sin(turn + e)) for e in (2, -2)], fill=red)
    man = soldier("CSWORD", 2, 0)
    man = resized(man, (round(man.width * 66 / man.height), 66))
    src = tile(compose((sheet.resize((76, 82), Image.LANCZOS), 41, 46), (man, 41, 45), sharp=50))
    return framed_man(src.convert("RGBA"))


def framed_man(src):
    """the man and the arrows without the parchment, on the dark leather"""
    p = src.load()

    def parchment(x, y):
        r, g, b, _ = p[x, y]
        return x < 5 or y < 5 or x >= 38 or y >= 40 or r > 150 and g > 130 and r - b > 25 and g - b > 15

    back = game.frame("SECSKILL")
    out = back.copy()
    q, leather = out.load(), back.load()
    drawn = {(x, y) for x in range(44) for y in range(44) if not parchment(x, y)}
    for at in drawn:
        q[at] = p[at]
    for y in range(3, 41):                  # a thin warm rim keeps the dark clothes apart from the leather
        for x in range(3, 41):
            if (x, y) not in drawn and drawn & {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}:
                r, g, b, _ = leather[x, y]
                q[x, y] = ((r + 190) // 2, (g + 150) // 2, (b + 90) // 2, 255)
    for y in range(18, 41):                 # white glints below the sword read as dirt
        for x in range(3, 41):
            if min(q[x, y][:3]) > 165:
                near = [q[x + i, y + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]
                near = sorted((c for c in near if min(c[:3]) <= 165), key=sum)
                q[x, y] = near[len(near) // 2]
    return out


def _comet(w, h, tone, seed):
    """the head of the game's Ice Bolt with a full tail; the sprite's own tail is loose dots, unreadable when small"""
    head = cropped(game.frame("C08SPW0", 5))
    head = cropped(head.crop((head.width - 50, 0, head.width, head.height)))
    length, height = round(head.width * 2.35), head.height
    out = Image.new("RGBA", (length, height))
    q, p, rnd = out.load(), head.load(), random.Random(seed)
    start, middle = length - head.width, (height - 1) / 2
    reach = [rnd.uniform(.62, 1) for _ in range(height)]
    for y in range(height):
        for x in range(length - 1, -1, -1):
            t = (length - 1 - x) / (length - 1)              # 0 at the head, 1 at the end of the tail
            row = middle + (y - middle) / (1 if t < .26 else max(.05, 1 - ((t - .26) / .74) ** 1.15))
            if not 0 <= row <= height - 1:
                continue
            row, at = round(row), x - start
            if at >= 0 and p[at, row][3] > 200 and (at > 14 or at > rnd.random() * 14):
                q[x, y] = p[at, row]
                continue
            filled = [i for i in range(max(0, at), head.width) if p[i, row][3] > 200]
            if not filled or at >= 0 and filled[0] > at + 30:
                continue
            near = filled[:7]                                # the colours of the head drawn out, darker with distance
            c = [sum(p[i, row][k] for i in near) / len(near) for k in range(3)]
            far = min(1, max(0, (t - .30) / .60))
            c = [int(a * (1 - far) + b * far) for a, b in zip(c, (52, 74, 190))]
            q[x, y] = (*c, int(255 * min(1, 1.9 * max(0, 1 - t / reach[row]))))
    out = resized(out, (w, h))
    toned = [c.point(lambda v, t=t: min(255, int(v * t))) for c, t in zip(out.convert("RGB").split(), tone)]
    toned = Image.merge("RGB", toned).convert("RGBA")
    toned.putalpha(out.getchannel("A"))
    return turned(toned, -38)


def spell_echo():
    """an ice bolt and its echo: the same bolt again, a little smaller and dimmer"""
    return tile_to_edges(over(empty(), layer(_comet(76, 22, (.74, .74, .95), 5), 49, 32),
                              layer(_comet(92, 27, (1, 1, 1), 3), 34, 52)))


def build(source):
    """-> {file name: picture}; source(name) gives a picture of another mod"""
    return {
        "archmage": on_dark((piece(124, 40), 22, 22)),
        "armorsmith": on_dark((breastplate(), 22, 22), (piece(111, 20, tint=True), 34, 32)),
        "butcher": on_dark((piece(7, 36, flip=True), 19, 21), (piece(7, 36), 25, 23)),
        "charge": charge(),
        "counterspell": counterspell(),
        "elementalist": framed(source("elementalist").convert("RGBA")),
        "focus": on_dark((piece(85, 40), 22, 22)),
        "hunter": on_dark((piece(60, 40), 19, 22), (piece(53, 27), 28, 30)),
        "imbuedArrows": on_dark((piece(62, 40), 22, 22)),
        "maneuver": maneuver(),
        "marshal": marshal(),
        "pathfinder": on_dark((piece(98, 40), 22, 22)),
        "schoolSwitch": school_switch(),
        "spellEcho": spell_echo(),
        "spellbreaker": spellbreaker(),
        "treasurer": on_dark((piece(115, 40), 22, 22)),
        "unyielding": on_dark((piece(12, 42), 22, 22), (piece(12, 42, flip=True), 22, 22), (piece(18, 28), 22, 25)),
    }
