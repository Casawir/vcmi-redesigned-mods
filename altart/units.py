"""The added elements of the prototype units. Pictures come from the player's own H3sprite.lod."""
import functools
import math

from PIL import Image, ImageFilter

from . import defio
from . import lod
from .engine import Layer, luma, noise, parts_of, silhouette


@functools.lru_cache(maxsize=None)
def h3(name):
    """All pictures of a game DEF as RGBA."""
    d = defio.read_def(lod.read(name))
    out = []
    for _, items in d["groups"]:
        for _, off in items:
            w, h, px = d["frames"][off]
            im = Image.new("RGBA", (w, h))
            im.putdata([(*d["palette"][i], 255) if i > 7 else (0, 0, 0, 0) for i in px])
            out.append(im)
    return out


# ---------------------------------------------------------------- Rune Axeman: mace -> axe
MACE = (52, 98, 212)      # dark, middle and bright steel of the mace this unit had in the installed game


@functools.lru_cache(maxsize=None)
def axe_head():
    """The double axe of game artifact 100, blade edge up, without its star of light; its red stones become brass, the metal of his trims."""
    im = h3("artifact.def")[100].crop((7, 14, 38, 42)).rotate(180)
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            middle = abs(x - im.width / 2) <= 3
            if a and r > g * 1.25 and not middle:
                px[x, y] = (0, 0, 0, 0)
            elif a:
                l = luma((r, g, b)) * (1.05 if middle else 1)
                px[x, y] = tuple(int(min(255, l * k)) for k in ((1.22, 0.96, 0.5) if middle else (0.98, 1.0, 1.02))) + (255,)
    return im, (15.5, 14)


@functools.lru_cache(maxsize=None)
def haft():
    """A strip of the wrapped haft of game artifact 7."""
    im = h3("artifact.def")[7].rotate(-38.5, Image.Resampling.BICUBIC, expand=True)
    return im


#        hand x, y, mace head x, y; b = the body hides the weapon
AXE = {
    "0.0": (176, 236, 184, 234), "0.1": (178, 236, 186, 235), "0.2": (184, 237, 192, 232),
    "0.3": (190, 236, 197, 226), "0.4": (194, 235, 200, 220), "0.5": (196, 232, 201, 215),
    "0.6": (200, 232, 202, 214), "0.7": (197, 233, 201, 218), "0.8": (191, 236, 197, 224),
    "0.9": (182, 236, 189, 231), "1.0": (182, 238, 194, 229), "1.1": (187, 237, 197, 227),
    "1.2": (191, 236, 198, 226), "1.3": (192, 236, 197, 225), "1.4": (188, 237, 197, 227),
    "1.5": (182, 238, 194, 229),
    "3.0": (196, 227, 201, 206), "3.1": (195, 228, 202, 208), "3.2": (194, 232, 204, 213),
    "3.3": (191, 235, 205, 220), "3.4": (187, 237, 204, 226), "3.5": (182, 238, 196, 230),
    "4.0": (179, 239, 188, 228), "4.1": (177, 241, 180, 230), "4.2": (176, 242, 175, 233),
    "4.3": (175, 242, 171, 234),
    "5.0": (172, 228, 163, 211), "5.1": (171, 231, 158, 218), "5.2": (170, 231, 158, 223),
    "5.3": (172, 231, 164, 226), "5.4": (173, 236, 171, 232), "5.5": (167, 247, 176, 257, "b"),
    "5.6": (168, 257, 181, 265, "b"),
    "7.0": (179, 240, 186, 231), "7.1": (176, 241, 175, 231),
    "11.0": (201, 226, 201, 205), "11.1": (197, 197, 179, 191), "11.2": (182, 195, 169, 205),
    "11.3": (198, 196, 185, 189), "11.4": (218, 206, 221, 189), "11.5": (228, 224, 242, 211),
    "11.6": (221, 240, 240, 234), "11.7": (198, 244, 217, 241),
    "12.0": (198, 226, 197, 204), "12.1": (193, 198, 174, 190), "12.2": (180, 193, 161, 202),
    "12.3": (201, 197, 186, 183), "12.4": (221, 222, 228, 206), "12.5": (217, 243, 229, 245),
    "12.6": (201, 246, 210, 252), "12.7": (185, 242, 196, 242),
    "13.0": (191, 226, 190, 204), "13.1": (189, 196, 173, 191), "13.2": (182, 193, 165, 203),
    "13.3": (195, 194, 184, 181), "13.4": (207, 219, 209, 201), "13.5": (200, 239, 206, 244),
    "13.6": (194, 243, 199, 248), "13.7": (187, 240, 198, 236),
    "20.0": (179, 238, 189, 231), "20.1": (177, 236, 185, 233), "21.0": (175, 236, 184, 233),
    "21.1": (178, 237, 188, 233),
}


AT_REST = {"1.0", "1.1", "1.2", "1.3", "1.4", "1.5", "2.0", "3.5", "4.0", "7.0", "7.1"}


def held(hx, hy, reach=19, lean=38):
    """Standing and turning, he holds the axe across his chest, the head up and forward."""
    return hx + reach * math.sin(math.radians(lean)), hy - reach * math.cos(math.radians(lean))


def drop_butt(layer, plain, hx, hy):
    """The mace haft reaches further below the hand than the short end the axe gets: take off what sticks out
    further left than the leg below."""
    leg = min((x for y in range(hy + 9, hy + 12) for x in range(hx - 6, hx + 11) if plain.solid(x, y)), default=hx - 3)
    for y in range(hy + 3, hy + 9):
        for x in range(hx - 20, min(leg, hx - 1)):
            if layer.solid(x, y):
                layer.erase(x, y)


# where something else as pale lies just beyond the haft end: 13.3 has the right horn there
BUTT = {"13.3": 9}


def pale(c):
    """Steel of the mace haft, as the unit was drawn before repainting."""
    return c and max(c) - min(c) < 70 and luma(c) > 100


def butt_length(plain, hx, hy, dx, dy, reach=13):
    """How far the mace haft sticks out beyond the hand, going (dx, dy) from it."""
    end, gap = 0.0, 0
    for step in range(6, reach * 2 + 1):            # the hand itself is 3 pixels wide
        t = step / 2
        if any(pale(plain.rgb(round(hx + dx * t - dy * s), round(hy + dy * t + dx * s))) for s in (-1, 0, 1)):
            end, gap = t, 0
        elif (gap := gap + 1) > 6:                  # the haft has dark bands this long
            break
    return end and end + 1                          # the light tip is one pixel wide


def breastplate(layer, plain, sheet, hole, mx, my):
    """With the axe held elsewhere the place of the ball is bare chest. Take the plate from the blocking frame, where the
    ball is more to the side: same palette, shifted until the head and shoulders match. Its own ball is not copied."""
    w, _, px = sheet["frames"][dict(sheet["groups"])[4][1][1]]
    ball = AXE["4.1"][2:4]
    above = [(x, y, plain.rgb(x, y)) for y in range(my - 22, my - 7) for x in range(mx - 9, mx + 12) if plain.solid(x, y)]

    def misfit(shift):
        total = 0
        for x, y, c in above:
            i = px[(y + shift[1]) * w + x + shift[0]]
            total += sum(abs(a - b) for a, b in zip(c, plain.palette[i])) if i > 7 else 300
        return total

    dx, dy = min(((i, j) for i in range(-12, 13) for j in range(-6, 7)), key=misfit)
    for x, y in hole | {(mx + i, my + j) for i in range(-8, 9) for j in range(-8, 9) if i * i + j * j <= 56}:
        i = px[(y + dy) * w + x + dx]
        dull = (c := plain.rgb(x, y)) and max(c) - min(c) < 40        # the ball's rim and the shade under it
        if layer.solid(x, y) and i > 7 and ((x, y) in hole or dull) and math.dist((x + dx, y + dy), ball) > 7.5:
            layer.new.pop((x, y), None)
            layer.px[y * layer.w + x] = i
            layer.changed.add((x, y))


def darken_butt(layer, plain, hx, hy, dx, dy, butt):
    """What still shows of the pale haft end, beside the new wood, becomes its dark outline."""
    for step in range(6, int(butt * 2) + 1):
        for side in (-2, -1, 0, 1, 2):
            x, y = round(hx + dx * step / 2 - dy * side), round(hy + dy * step / 2 + dx * side)
            if pale(plain.rgb(x, y)) and layer.solid(x, y) and (x, y) not in layer.changed:
                layer.put(x, y, (52, 36, 26))


def rune_axeman(key, layer, plain, sheet):
    hx, hy, mx, my, *flag = AXE[key]
    behind = bool(flag)
    # with the axe held elsewhere the ball's place shows, so its cream highlights have to go too
    grey = lambda c: c and max(c) - min(c) < (28 if key in AT_REST else 26)
    hole, ball = set(), None
    if not behind:
        mx, my = centre_ball(plain, mx, my)
        hole = drop_mace(layer, plain, mx, my, grey)
        ball = mx, my
    # the mace haft goes on beyond the hand: make it the wooden end of the axe's
    away = math.hypot(hx - mx, hy - my) or 1
    dx, dy = (hx - mx) / away, (hy - my) / away
    butt = 0 if behind else min(butt_length(plain, hx, hy, dx, dy), BUTT.get(key, 99))
    if key in AT_REST:
        # the axe sits at another angle: darken what is left of the old end and give the new haft a short one
        darken_butt(layer, plain, hx, hy, dx, dy, butt)
        if key != "7.1":
            breastplate(layer, plain, sheet, hole, mx, my)
        butt = 4
        mx, my = held(hx, hy)
        drop_butt(layer, plain, hx, hy)
    length = math.hypot(mx - hx, my - hy) or 1
    ux, uy = (mx - hx) / length, (my - hy) / length
    angle = 6 * round(math.degrees(math.atan2(ux, -uy)) / 6)
    ux, uy = math.sin(math.radians(angle)), -math.cos(math.radians(angle))
    hand = lambda x, y: math.hypot(x - hx, y - hy) < 3.2
    skin = lambda x, y: hand(x, y) and (c := plain.rgb(x, y)) and c[0] > c[2] * 1.25
    # the ball ends where the axe's haft ends: put the middle of the blades on it
    squash = max(0.86, min(1.0, length / 17))   # a small range, or the head would seem to change size
    for step in range(-int(butt * 2), int(length * 2)):
        t = step / 2
        for side in (-1, 0, 1):
            x, y = round(hx + ux * t - uy * side * 0.9), round(hy + uy * t + ux * side * 0.9)
            # below the hand the haft only covers what is there, so the silhouette does not grow
            if skin(x, y) or behind and layer.solid(x, y) or t < 0 and not plain.solid(x, y):
                continue
            wood = haft().getpixel((haft().width // 2 + side * 2, int(haft().height * 0.55 + abs(t)) % haft().height))
            base = (118, 74, 40) if wood[3] < 128 else wood[:3]
            lit = side * (1 if -uy - ux > 0 else -1)      # the light stays at the upper right
            layer.put(x, y, [v * (0.45, 0.95, 1.05)[lit + 1] for v in base])
    if key not in AT_REST:
        darken_butt(layer, plain, hx, hy, dx, dy, butt)
    head, middle = axe_head()
    layer.stamp(head, 0.72, angle, middle, (mx, my), squash, behind=behind, keep=skin, tone=MACE)
    if key in AT_REST:
        # the dark ends of the ball's spikes, which the axe no longer covers, would float in the air
        for part in parts_of(silhouette(layer))[1:]:
            if len(part) <= 8 and any(math.dist(p, ball) <= 14 for p in part):
                for x, y in part:
                    layer.erase(x, y)


def centre_ball(plain, mx, my):
    """The ball is the brightest round spot: settle the hand-read centre on it."""
    def score(cx, cy):
        s = 0
        for j in range(-5, 6):
            for i in range(-5, 6):
                c = plain.rgb(cx + i, cy + j)
                if c and max(c) - min(c) < 26:
                    s += luma(c) * (1.2 if i * i + j * j <= 6 else 0.4 if i * i + j * j <= 25 else -0.2)
        return s
    return max(((cx, cy) for cx in range(mx - 2, mx + 3) for cy in range(my - 2, my + 3)),
               key=lambda p: score(*p))


def touches_body(plain, x, y, mx, my):
    """Whether a coloured, not steel, pixel of the figure is next to this one."""
    return any((c := plain.rgb(x + i, y + j)) and max(c) - min(c) >= 40 for i in (-1, 0, 1) for j in (-1, 0, 1))


def drop_mace(layer, plain, mx, my, grey):
    """Take the ball and its spikes away; where the body was behind them, continue its colours. Returns those pixels."""
    hole = set()
    for y in range(my - 15, my + 16):
        for x in range(mx - 15, mx + 16):
            d = math.hypot(x - mx, y - my)
            c = plain.rgb(x, y)
            if not c or d > 15 or not grey(c):
                continue
            around = sum(plain.solid(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
            if d <= 5.6 or d <= 12 and luma(c) > 170 or around <= 6 and not touches_body(plain, x, y, mx, my):
                hole.add((x, y))
    for x, y in hole:
        body = [layer.rgb(x + i, y + j) or plain.rgb(x + i, y + j) for i in range(-7, 8) for j in range(-7, 8)
                if (x + i, y + j) not in hole and plain.solid(x + i, y + j)
                and math.hypot(x + i - mx, y + j - my) > 6]
        ring = [(x + i, y + j) for i in range(-3, 4) for j in range(-3, 4) if (x + i, y + j) not in hole]
        if ring and sum(plain.solid(*p) for p in ring) * 2 > len(ring) or not ring and len(body) > 60:
            body.sort(key=luma)
            layer.put(x, y, body[len(body) // 3])
        else:
            layer.erase(x, y)
    return hole


# ---------------------------------------------------------------- Penitent Knight: burning sword
#        blade at the guard x, y, tip x, y, strength of the fire
SWORD = {
    "0.0": (196, 228, 240, 199), "0.1": (183, 234, 234, 234), "0.2": (176, 232, 224, 245),
    "0.3": (184, 229, 240, 233), "0.4": (193, 228, 247, 215), "0.5": (206, 226, 240, 196),
    "0.6": (211, 224, 225, 186), "0.7": (211, 217, 216, 178), "0.8": (210, 217, 225, 177),
    "0.9": (200, 225, 240, 189), "1": (205.7, 219, 205.7, 272),
    "3.1": (162, 198, 169, 150), "3.2": (142, 214, 128, 191), "3.3": (157, 199, 107, 172),
    "3.4": (216, 219, 245, 260), "4.3": (222, 212, 254, 189), "5.1": (216, 227, 223, 269),
    "5.2": (161, 199, 169, 150), "5.3": None, "5.4": (181, 218, 185, 240, 0.8),
    "5.5": (181, 218, 185, 240, 0.7), "5.6": (181, 218, 185, 240, 0.6),
    "5.7": (182, 218, 185, 240, 0.5), "5.8": (182, 218, 185, 240, 0.0),
    "7.1": (195.7, 222, 195.7, 274),
    "11.1": (194, 217, 231, 250), "11.2": (163, 200, 170, 152), "11.3": (151, 201, 115, 159),
    "11.4": (156, 189, 114, 155), "11.5": (167, 183, 118, 158), "11.6": (232, 219, 279, 193),
    "11.8": (218, 221, 233, 183), "11.9": (216, 219, 246, 260), "12.7": (240, 233, 296, 237),
    "12.8": (237, 228, 294, 218), "12.9": (231, 218, 278, 188),
}


@functools.lru_cache(maxsize=None)
def grain(phase):
    """Light and dark of the game's fire wall, pixel for pixel, from the middle of the column where it
    fills the whole width; -1 to 1 around the local mean."""
    im = h3("c07spf61.def")[phase % 10].crop((12, 60, 34, 108)).convert("L")
    soft = im.filter(ImageFilter.BoxBlur(5))
    return {(x, y): max(-1.0, min(1.0, (im.getpixel((x, y)) - soft.getpixel((x, y))) / 28))
            for x in range(im.width) for y in range(im.height)}


def ramp(*stops):
    def at(t):
        t *= len(stops) - 1
        i = min(int(t), len(stops) - 2)
        return tuple(int(a + (b - a) * (t - i)) for a, b in zip(stops[i], stops[i + 1]))
    return at


RAMPS = {
    "fire": ramp((92, 18, 4), (176, 48, 6), (228, 104, 14), (250, 178, 48), (255, 240, 168)),
    "foam": ramp((10, 26, 52), (22, 66, 108), (48, 124, 164), (120, 196, 216), (232, 250, 252)),
}


@functools.lru_cache(maxsize=1 << 20)
def lattice(*key):
    return noise(*key)


def smooth(x, y, z, seed):
    """Value noise in [0, 1) without jumps between neighbouring pixels and frames."""
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = (v * v * (3 - 2 * v) for v in (x - xi, y - yi, z - zi))
    total = 0.0
    for i, wx in ((0, 1 - fx), (1, fx)):
        for j, wy in ((0, 1 - fy), (1, fy)):
            for k, wz in ((0, 1 - fz), (1, fz)):
                total += wx * wy * wz * lattice(seed, xi + i, yi + j, zi + k)
    return total


def burn(layer, source, height, phase, colours, wind=0.0, sway=2.6, keep=None, behind=None, gap=0.0, glow=0.86,
         fine=2.0, spread=None):
    """Let the pixels of `source` burn: flames rise from them, uneven in height, with the grain of the
    game's fire wall. wind: pixels blown sideways per pixel risen. gap: share of the source left bare.
    fine: width of one flame in pixels. spread: sideways drift of a source pixel, to open a flame up."""
    light = grain(phase)
    seen = {}
    for sx, sy in source:
        tall = height * (max(0.0, smooth(sx / fine, sy / fine, phase / 1.4, "tall") - gap) / (1 - gap)) ** 1.8 * 2.6
        if tall <= 1:
            continue
        x, drift = float(sx), spread(sx, sy) if spread else 0.0
        for step in range(int(tall)):
            age = step / tall
            # two pixels wide at the foot, one at the tip
            for i in (0, 1) if age < 0.55 else (0,):
                p = math.floor(x) + i, sy - step
                if p not in seen or age < seen[p][0]:
                    seen[p] = age, sx
            x += wind + drift * (1 - age) + (smooth(x / 3, (sy - step) / 4 + phase * 1.3, phase / 2, "bend") - 0.5) * sway * 0.55
    for (x, y), (age, qx) in seen.items():
        if keep and keep(x, y) or behind and behind(x, y):
            continue
        heat = glow * (1 - age) ** 0.8 + 0.2 * light[x % 22, (y + 3 * phase) % 48]
        layer.put(x, y, RAMPS[colours](max(0.0, min(1.0, heat))))
    return seen


def penitent_knight(key, layer, plain, blade=None):
    where = blade or SWORD.get(key) or SWORD.get(key.split(".")[0]) or (None if key in SWORD else SWORD["1"])
    if not where:
        return
    bx, by, tx, ty, *power = where
    power = power[0] if power else 1.0
    group, number = map(int, key.split("."))
    length = math.hypot(tx - bx, ty - by)
    ux, uy = (tx - bx) / length, (ty - by) / length
    blade = {}
    for y in range(int(min(by, ty)) - 3, int(max(by, ty)) + 4):
        for x in range(int(min(bx, tx)) - 3, int(max(bx, tx)) + 4):
            along, off = (x - bx) * ux + (y - by) * uy, abs((x - bx) * -uy + (y - by) * ux)
            if 0 <= along <= length + 1 and off < 2.7 and plain.solid(x, y):
                blade[x, y] = off, along / length
    lights = lambda x, y: group == 5 and (c := plain.rgb(x, y)) and c[0] > 120 and c[1] > 100
    if power:
        # an upright blade burns along itself; a level one sends its flames up
        upright = abs(uy) ** 3
        side = lambda x, y: ((x - bx) * -uy + (y - by) * ux) * (1 if uy < 0 else -1) * 0.22 * upright
        burn(layer, {p for p, (off, t) in blade.items() if t > 0.09},
             (8.5 + 2.5 * upright) * power, group * 7 + number, "fire", wind=-0.2 * ux, sway=2.2, keep=lights,
             fine=2.25, spread=side)
    for (x, y), (off, t) in blade.items():  # the hot blade shows through its fire
        if lights(x, y):
            continue
        if off < 0.8:
            layer.put(x, y, (255, 246, 186) if power
                      else RAMPS["fire"](0.45 + 0.2 * noise(x, y)))
        elif not power:
            layer.put(x, y, RAMPS["fire"](0.2))


# ---------------------------------------------------------------- Raging Kelpie: antlers, water mane
#        eye x, y, nostril x, y, view: s right, l left, f front (then the first point is the crown),
#        size, b = behind the head
HEAD = {
    "0.0": (258, 201, 266, 211), "0.1": (258, 201, 266, 210), "0.2": (258, 201, 266, 210),
    "0.3": (258, 201, 266, 210), "0.4": (257, 201, 265, 210), "0.5": (257, 201, 265, 210),
    "0.6": (256, 198, 265, 207),
    "1.0": (254, 196, 264, 203), "1.1": (254, 196, 264, 203), "1.2": (255, 196, 265, 203),
    "1.3": (255, 196, 265, 203), "1.4": (255, 196, 265, 203), "1.5": (254, 196, 264, 203),
    "1.6": (252, 196, 262, 204), "1.7": (250, 197, 259, 204), "1.8": (251, 196, 260, 204),
    "1.9": (253, 196, 263, 203), "1.10": (254, 196, 264, 203),
    "3.0": (254, 196, 264, 203), "3.1": (241, 187, 252, 187), "3.2": (227, 184, 217, 188, "l"),
    "3.3": (210, 188, 201, 199, "l"), "3.4": (222, 184, 230, 203, "f"), "3.5": (232, 183, 244, 200, "f"),
    "3.6": (247, 194, 257, 200),
    "4.0": (254, 196, 263, 203), "4.1": (255, 200, 263, 209), "4.2": (256, 209, 259, 221),
    "4.3": (253, 219, 252, 230), "4.4": (251, 222, 248, 231), "4.5": (253, 220, 252, 230),
    "4.6": (257, 211, 259, 223), "4.7": (256, 201, 263, 210),
    "5.0": (254, 196, 263, 203), "5.1": (247, 187, 258, 191), "5.2": (228, 177, 238, 174, "s", 0.8, "b"),
    "5.3": (218, 177, 222, 170, "s", 0.75, "b"), "5.4": (222, 182, 218, 184, "l", 0.65, "b"),
    "5.5": (220, 202, 217, 204, "l", 0.5, "b"),
    "7.0": (237, 191, 239, 211, "f"), "7.1": (228, 193, 228, 214, "f"),
    "11.0": (253, 196, 262, 203), "11.1": (252, 191, 260, 199), "11.2": (252, 191, 257, 200),
    "11.3": (258, 194, 261, 206), "11.4": (263, 208, 264, 219), "11.5": (265, 213, 263, 224),
    "11.6": (266, 211, 265, 222), "11.7": (266, 202, 268, 214), "11.8": (258, 197, 266, 206),
    "12.0": (253, 196, 263, 203), "12.1": (250, 193, 259, 202), "12.2": (248, 193, 256, 203),
    "12.3": (255, 199, 261, 210), "12.4": (263, 210, 267, 222), "12.5": (265, 214, 269, 226),
    "12.6": (266, 211, 269, 222), "12.7": (262, 204, 269, 214), "12.8": (256, 198, 266, 206),
    "13.0": (253, 196, 262, 203), "13.1": (243, 190, 253, 197), "13.2": (232, 179, 238, 194, "f"),
    "13.3": (235, 184, 239, 203, "f"), "13.4": (245, 204, 244, 226, "f"), "13.5": (248, 214, 244, 236, "f"),
    "13.6": (251, 211, 249, 232, "f"), "13.7": (255, 209, 259, 221), "13.8": (254, 199, 263, 207),
    "13.9": (253, 195, 262, 202), "20.1": (256, 198, 265, 206),
}


@functools.lru_cache(maxsize=None)
def antlers(view, picture):
    """The antlers of the stag on the same town's portrait, as on the kelpie's own portrait.
    picture(name) opens a picture of the town."""
    from . import portraits  # portraits imports this module
    im = portraits.stag_antlers(picture)
    z = portraits.Z // 2
    im = im.convert("RGBa").resize((im.width // z, im.height // z), Image.Resampling.BOX).convert("RGBA")
    pivot = 50, 48
    if view == "l":
        im, pivot = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (im.width - pivot[0], pivot[1])
    return im, pivot


def paint_mane(plain, layer):
    mane = set()
    for y in range(plain.h):
        for x in range(plain.w):
            c = plain.rgb(x, y)
            if c and c[1] >= c[2] * 1.12 and c[0] >= c[2] * 1.05 and not (c[0] > 170 and c[2] < 90):
                mane.add((x, y))
    if mane:
        # the strands stay, painted as running water
        ordered = sorted(luma(plain.rgb(*p)) for p in mane)
        low, high = ordered[len(ordered) // 20], ordered[-len(ordered) // 20]
        for p in mane:
            t = (luma(plain.rgb(*p)) - low) / (high - low + 1)
            layer.put(*p, RAMPS["foam"](max(0.0, min(1.0, t * 0.9))))


def raging_kelpie(key, layer, plain, picture):
    paint_mane(plain, layer)
    if key not in HEAD:
        return
    x, y, nx, ny, *more = HEAD[key]
    view, size, behind = (more[0] if more else "s"), (more[1] if len(more) > 1 else 1.0), len(more) > 2
    turn = 6 * round(math.degrees(math.atan2(ny - y, nx - x)) / 6)  # steps, or the antlers would shimmer
    eye = [(i, j) for i in range(x - 2, x + 3) for j in range(y - 2, y + 3)
           if (c := plain.rgb(i, j)) and c[0] > 120 and c[1] > 130 and c[2] < c[1] * 0.55]
    im, pivot = antlers(view, picture)
    if view == "f":
        layer.stamp(im, 0.4 * size, turn - 90, pivot, (x, y + 2), behind=behind, cover=0.3, tone=HORN)
        return
    dx, dy = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    if eye:
        x, y = sum(p[0] for p in eye) / len(eye), sum(p[1] for p in eye) / len(eye)
    up = (dy, -dx) if view == "s" else (-dy, dx)
    at = x - 3.5 * dx * size + 3.6 * up[0] * size, y - 3.5 * dy * size + 3.6 * up[1] * size
    at = round(at[0]), round(at[1])
    angle = turn - 30 if view == "s" else turn - 150
    layer.stamp(im, 0.42 * size, angle, pivot, at, behind=behind, cover=0.3, tone=HORN)


HORN = (70, 138, 214)     # dark, middle and bright tone of the kelpie's own hide in the installed game


UNITS = {"runeAxeman": rune_axeman, "penitentKnight": penitent_knight, "ragingKelpie": raging_kelpie}


# ---------------------------------------------------------------- portraits
class Picture(Layer):
    """A portrait: the same drawing calls on an RGBA picture. figure: mask of the creature."""

    def __init__(self, image, figure=None):
        self.image, self.w, self.h = image.convert("RGBA"), *image.size
        self.figure, self.new, self.changed, self.shaded = figure, {}, set(), set()

    def solid(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and (
            self.figure.getpixel((x, y)) > 127 if self.figure else self.image.getpixel((x, y))[3] > 0)

    def rgb(self, x, y):
        return self.image.getpixel((x, y))[:3] if self.solid(x, y) else None

    def result(self):
        out = self.image.copy()
        for p, c in self.new.items():
            out.putpixel(p, (*c, 255))
        return out
