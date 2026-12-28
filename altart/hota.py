"""The added elements of the Factory and Bulwark units."""
import functools
import math

from PIL import Image, ImageDraw

from . import engine, pieces
from .engine import luma, noise, parts_of
from .more import pixels, turned
from .units import RAMPS, burn, h3, ramp

IVORY = (60, 142, 224)


def place(key):
    return tuple(map(int, key.split(".")))


# ------------------------------------------------------------------------------------- Factory
@functools.lru_cache(maxsize=None)
def quill(colour, narrow, amount=0.85):
    """The feather of artifact 90 in another colour and narrower."""
    im, (px, py) = pieces.tinted(pieces.feather(), colour, amount)
    thin = im.rotate(-8, Image.Resampling.BICUBIC, center=(px, py)).resize((round(im.width * narrow), im.height), Image.Resampling.LANCZOS)
    return thin, (px * narrow, py)


def sharpshooter(key, layer, plain, ctx):
    """Two long pheasant feathers in the band of his hat."""
    x, y, angle, view = ctx.at
    for colour, lean, size in (((138, 58, 36), -64, 0.17), ((176, 128, 74), -44, 0.2)):
        im, pivot = quill(colour, 0.6)
        layer.stamp(im, size, angle + lean, pivot, turned((x, y), -4, -4, angle), cover=0.38, tone=(34, 86, 176))


@functools.lru_cache(maxsize=None)
def dynamite():
    """A bundle of five sticks, eight times the size it has on the portrait. The red is the glass of artifact 96, the
    cord round them the rope of artifact 61."""
    tube = h3("artifact.def")[96].convert("RGB").resize((352, 352), Image.Resampling.BICUBIC).rotate(-39, Image.Resampling.BICUBIC, expand=True)
    red = tube.crop((213, 200, 299, 340))
    rope = h3("artifact.def")[61].convert("RGB")
    cord = [c for c in rope.getdata() if c[0] > 90 and c[0] > c[2] * 1.2][:40:7]
    out = Image.new("RGBA", (176, 250))
    pen = ImageDraw.Draw(out)
    for x, y, tall, light in ((34, 40, 176, 0.62), (92, 36, 180, 0.66), (4, 58, 164, 0.9), (62, 62, 164, 1.0), (118, 56, 162, 0.94)):
        shade = lambda c, k=1.0: tuple(min(255, round(v * light * k)) for v in c)
        for i in range(2):          # the fuse, a light and a dark side
            pen.line([(x + 27 + i * 5, y), (x + 25 + i * 5, y - 16), (x + 32 + i * 5, y - 32), (x + 44 + i * 4, y - 40)], fill=(*shade((176, 156, 118), (1, 0.45)[i]), 255), width=6)
        stick = red.resize((54, tall), Image.Resampling.BICUBIC)
        stick = Image.eval(stick, lambda v: round(v * light)).convert("RGBA")
        ends = Image.new("L", stick.size)
        ImageDraw.Draw(ends).rectangle((0, 0, 54, tall - 14), fill=255)
        ImageDraw.Draw(ends).ellipse((0, tall - 28, 53, tall - 1), fill=255)
        out.paste(stick, (x, y), ends)
        pen.ellipse((x, y - 11, x + 53, y + 11), fill=(*shade((116, 74, 48)), 255))         # the paper turned in at the end
        pen.ellipse((x + 6, y - 8, x + 48, y + 7), fill=(*shade((196, 158, 112)), 255))
    for top in (112, 172):          # tied twice; the cord goes round the front sticks
        for x in range(2, 174):
            stick = min(abs(x - c) for c in (31, 89, 145)) / 29
            y = top + 9 * (1 - ((x - 88) / 88) ** 2) - 5 * stick
            for j in range(15):
                c = cord[(x // 5 + j // 4) % len(cord)]
                k = (1.05 - 0.6 * stick ** 2) * (1.1 - 0.05 * j)
                out.putpixel((x, round(y) + j), (*(min(255, round(v * k)) for v in c), 255))
    return out, (88, 236)


def saboteur(key, layer, plain, ctx):
    """A bundle of dynamite on her back."""
    x, y, angle, view = ctx.at
    im, pivot = dynamite()
    side = 0 if view == "f" else -12
    layer.stamp(im, 0.1, angle - 14, pivot, turned((x, y), side, 14, angle), behind=True, cover=0.4)


@functools.lru_cache(maxsize=None)
def spike():
    """One horn of the Arch Devil, upright."""
    im, _ = pieces.bull_horns()
    im = im.crop((0, 0, 15, 20))
    return im, (12, 15)


def armadillo(key, layer, plain, ctx):
    """Long bone spikes along the back of the shell."""
    x, y, angle, view = ctx.at
    if place(key)[0] == 15 or place(key) in ((14, 1), (7, 1), (7, 2)):
        return
    im, pivot = spike()
    for along, size in ((-30, 0.9), (-16, 1.25), (0, 1.5), (16, 1.35)):
        px, _ = turned((x, y), along, -20, angle)
        # a paw or the frill may stand higher than the back: the first edge below them
        top = next((j for j in range(y - 21, y + 13) if not plain.solid(px, j - 1) and plain.solid(px, j) and plain.solid(px, j + 3)),
                   y - 20 if plain.solid(px, y - 21) else None)
        if top is None:
            continue
        layer.stamp(im, size, angle + 14 + along * 0.5, pivot, (px, top + 3), squash=0.86, behind=True, cover=0.4, tone=IVORY)


def automaton(key, layer, plain, ctx):
    """A blue gas flame at the mouth of the chimney."""
    x, y, angle, view = ctx.at
    group, number = place(key)
    mouth = [turned((x, y), d, -7, angle) for d in range(-3, 4)]
    burn(layer, mouth, 7.5, group * 7 + number, "cold", sway=2.0, fine=2.2)


def duelist(key, layer, plain, ctx):
    """An ostrich plume beside the feather, which turns white too."""
    x, y, angle, view = ctx.at
    for p in pixels(plain, lambda r, g, b: r > g * 1.7 and r > b * 1.45 and r > 60, (x - 28, y - 30, x + 22, y + 1)):
        l = 40 + luma(plain.rgb(*p)) * 1.9
        layer.put(*p, (l, l, l * 1.04))
    im, pivot = pieces.tinted(pieces.plume(), (226, 226, 232))
    layer.stamp(im, 1.15, angle - 52, pivot, turned((x, y), -1, -2, angle), cover=0.35, tone=(74, 150, 232))


def couatl(key, layer, plain, ctx):
    """A fan of long quetzal plumes behind the head."""
    x, y, angle, view = ctx.at
    for p in pixels(plain, lambda r, g, b: r > g * 1.3 and r > b * 1.12, (x - 40, y - 50, x + 60, y + 60)):
        dx, dy = turned((0, 0), p[0] - x, p[1] - y, -angle)
        if 11 < dx < 30 and 8 < dy < 26 and not view and place(key)[0] != 4 and place(key) not in ((20, 2), (20, 3), (20, 4)):       # the mouth stays red
            layer.put(*p, plain.rgb(*p))
    before = view in ("w", "k")           # he lowers his head in front of his wings or his neck: the plumes cover them, but not his mask and armour
    wings = pixels(plain, lambda r, g, b: r > g * 1.3 and r > b * 1.12 or luma((r, g, b)) < 40, (x - 40, y - 45, x + 20, y + 25)) if before else ()
    keep = (lambda i, j: plain.solid(i, j) and ((i, j) not in wings or math.hypot(i - x, j - y) < 9)) if before else None
    if view == "k":         # bowed to the front: his neck rises behind his head, and the plumes stand before it, behind the light mane
        neck = pixels(plain, lambda r, g, b: r > g * 1.5 and luma((r, g, b)) < 92 or luma((r, g, b)) < 34, (x - 40, y - 45, x + 40, y + 12))
        keep = lambda i, j: plain.solid(i, j) and (i, j) not in neck
    angle *= 1 if before else 0.4
    fan = range(-72, 73, 18) if view in ("f", "k") else range(-122, -9, 16)
    left = {"5.3": 0.6, "5.4": 0.3}.get(key, 1)           # the wind carries them off with his other feathers
    for n, lean in enumerate(fan):
        im, pivot = quill(((16, 110, 104), (30, 146, 116))[n % 2], 0.5, 0.92)
        root = turned((x, y), 0 if view in ("f", "k") else -5, 0, angle)
        long = (1.5, 1.8)[n % 2]
        out = layer.stamp(im, 0.24, angle + lean, pivot, turned(root, 0, -8, angle + lean), squash=long, behind=not before, keep=keep,
                          cover=0.36, tone=(22, 66, 168))
        for p in out:
            if noise("plume", *p) > left and not plain.solid(*p):
                layer.new.pop(p, None)


def contour(plain, long):
    """The outline of the unit from its topmost pixel down its back, at most `long` pixels of it."""
    solid = plain.solid
    y, x = min((y, x) for x, y in pixels(plain, lambda r, g, b: True))
    ring = (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)       # clockwise on the screen
    out, at = [(x, y)], 2
    while len(out) < long:
        for turn in range(8):       # keep the empty side on the right hand: against the clock round the unit
            i, j = ring[(at + 2 - turn) % 8]
            if solid(x + i, y + j):
                x, y, at = x + i, y + j, (at + 2 - turn) % 8
                break
        else:
            break
        if (x, y) == out[0]:
            break
        out.append((x, y))
    return out


def devourer(key, layer, plain, ctx):
    """A ridge of spines grows out of its back, in the colours of the skin beside each one."""
    if not pixels(plain, lambda r, g, b: True):
        return
    line = contour(plain, 128)
    for n, s in enumerate(range(14, len(line) - 8, 11)):
        (x0, y0), (x1, y1), (cx, cy) = line[s - 6], line[s + 6], line[s]
        along = math.hypot(x1 - x0, y1 - y0)
        if along < 7:
            continue
        tx, ty = (x1 - x0) / along, (y1 - y0) / along       # towards the tail
        nx, ny = ty, -tx
        if plain.solid(round(cx + nx * 5), round(cy + ny * 5)):
            nx, ny = -nx, -ny
        if plain.solid(round(cx + nx * 6), round(cy + ny * 6)) or plain.solid(round(cx + nx * 12), round(cy + ny * 12)):
            continue                # a fold of the body
        tall = (7.5 if ctx.small else 10.5) * (1 - 0.5 * s / 128) * (1, 0.8)[n % 2]
        skin = [c for d in range(2, 7) for e in (-2, 0, 2) if (c := layer.rgb(round(cx - nx * d + tx * e), round(cy - ny * d + ty * e)))]
        if not skin:
            continue
        skin = sorted(skin, key=luma)[len(skin) // 2]
        shape = {}
        for j in range(-14, 15):
            for i in range(-14, 15):
                up, side = i * nx + j * ny, i * tx + j * ty
                t = (up + 1.5) / (tall + 1.5)
                if 0 <= t <= 1:
                    across = (side - tall * 0.55 * t * t) / (3.6 * (1 - t) ** 0.8 + 0.5)
                    if abs(across) <= 1:
                        shape[cx + i, cy + j] = t, across
        for (x, y), (t, across) in shape.items():
            if plain.solid(x, y):
                continue
            light = 0.78 - 0.42 * across * (1 if tx - ty < 0 else -1) + 0.25 * (noise(x, y) - 0.5)
            pale = 0.65 * t * t
            k = engine.edge(shape, x, y) * light
            l = max(1.0, luma(skin))
            layer.put(x, y, [(v * 88 / l * (1 - pale) + w * pale) * k for v, w in zip(skin, (232, 214, 176))])


def dreadnought(key, layer, plain, ctx):
    """A second smokestack behind the first one, and fire in the mouths of both."""
    x, y, angle, view = ctx.at
    group, number = place(key)
    top = lambda at, up: [turned(at, d, up, angle) for d in range(-3, 4)]
    if view == "n":            # the second one is hidden by the body
        burn(layer, top((x, y), -12), 6.5, group * 7 + number + 3, "fire", sway=1.6, fine=2.4)
        return
    im = Image.new("RGBA", (15, 34))
    for j in range(34):
        for i in range(15):
            c = j > 8 and layer.rgb(x - 7 + i, y - 22 + j)         # above that there is only smoke
            if c and max(plain.rgb(x - 7 + i, y - 22 + j)) < 150:
                im.putpixel((i, j), (*c, 255))
    second = x - 9, y + 5
    layer.stamp(im, 0.9, 0, (7.5, 22.5), second, behind=True, cover=0.5)
    burn(layer, top(second, -11), 5, group * 7 + number, "fire", sway=1.6, fine=2.4, behind=plain.solid)
    burn(layer, top((x, y), -12), 6.5, group * 7 + number + 3, "fire", sway=1.6, fine=2.4)


# ------------------------------------------------------------------------------------- Bulwark
@functools.lru_cache(maxsize=None)
def round_shield():
    """The wooden shield of artifact 13."""
    im = h3("artifact.def")[13]
    return pieces.tinted((im.crop(im.getbbox()), (18, 20)), (112, 84, 58), 0.7)


def kobold(key, layer, plain, ctx):
    """A round shield slung over his backpack."""
    x, y, angle, view = ctx.at
    im, pivot = round_shield()
    if view == "f":
        # he faces us: only the rim of the shield shows past his back, seen from the side
        layer.stamp(im, 0.6, angle + 90, pivot, turned((x, y), -14, 0, angle), squash=0.62, behind=True, cover=0.5, tone=OAK)
    else:
        layer.stamp(im, 0.6, angle + 8, pivot, turned((x, y), -7, 3, angle), cover=0.5, tone=OAK)


OAK = (40, 84, 176)


def frost_elf(key, layer, plain, ctx):
    """A crest of ice crystals on the helmet, in the place of its old plume."""
    x, y, angle, view = ctx.at
    for p in plume(plain, x, y, angle) if key not in ("5.2", "5.3") else ():       # there the shield covers his head
        layer.erase(*p)
    im, pivot = crystals((150, 214, 236))
    layer.stamp(im, 0.5, angle - 8, pivot, turned((x, y), -3, -7, angle), behind=True, cover=0.4, tone=(54, 140, 240))


def plume(plain, x, y, angle):
    """The blue plume of the Steel elf, with its dark line, for a head at x, y."""
    box = x - 36, y - 40, x + 16, y + 16
    blue = pixels(plain, lambda r, g, b: b > r * 1.45 and b > 26, box)
    tip = turned((x, y), -2, -12, angle)                # of the helmet: the blue of his shield comes nowhere near it
    found = [part for part in parts_of(blue) if len(part) > 5 and min(math.hypot(i - tip[0], j - tip[1]) for i, j in part) < 7]
    if not found:
        return set()
    out = set().union(*found)
    line = pixels(plain, lambda r, g, b: luma((r, g, b)) < 46, (box[0], box[1], box[2], y + 2)) - out
    for _ in range(2):      # what is dark and touches nothing but the plume, other dark points and air
        near = {(i, j) for i, j in line if any((i + a, j + b) in out for a in (-1, 0, 1) for b in (-1, 0, 1))}
        out |= {(i, j) for i, j in near if not any(plain.solid(i + a, j + b) and (i + a, j + b) not in out and (i + a, j + b) not in line
                                                   for a in (-1, 0, 1) for b in (-1, 0, 1))}
    return out


@functools.lru_cache(maxsize=None)
def crystals(colour, amount=0.9):
    """The crystals of the adventure map, in another colour."""
    return pieces.tinted((h3("avtcrys0.def")[0].crop((30, 0, 66, 32)), (17, 27)), colour, amount)


def yeti(key, layer, plain, ctx):
    """Black bull horns at his temples."""
    x, y, angle, view = ctx.at
    near = spike()
    far = pieces.flip(near)
    if view == "b":
        near, far = far, near
    layer.stamp(far[0], 1.05, angle + 4, far[1], turned((x, y), 6, -5, angle), behind=True, cover=0.4, tone=[v * 0.8 for v in BLACK_HORN])
    layer.stamp(near[0], 1.3, angle - 6, near[1], turned((x, y), -7, -3, angle), behind=view != "", cover=0.4, tone=BLACK_HORN)


BLACK_HORN = (24, 58, 158)


DISC = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if i * i + j * j < 11]
# the staff where it is near the antlers: from the middle of the upper knob to the fist or to the other end
STAFF = {"3.0": (206, 191, 212, 202), "3.1": (199, 190, 206, 201), "3.2": (206, 192, 213, 202), "3.3": (216, 195, 221, 204),
         "11.3": (139, 198, 162, 180), "11.4": (184, 165, 190, 186), "11.5": (237, 192, 224, 205),
         "11.6": (238, 203, 224, 211), "12.2": (207, 177, 220, 200), "12.3": (176, 186, 197, 178), "12.4": (236, 195, 229, 206),
         "13.2": (217, 179, 224, 200), "13.3": (175, 191, 197, 183), "13.4": (243, 193, 228, 210), "14.1": (144, 199, 160, 200),
         "14.2": (139, 197, 162, 180), "14.3": (184, 164, 190, 186), "14.4": (237, 191, 224, 205), "15.2": (176, 186, 197, 178),
         "15.3": (242, 193, 228, 207), "16.2": (176, 191, 197, 183), "16.3": (242, 193, 228, 208), "17.2": (216, 194, 210, 205),
         "17.3": (208, 183, 212, 199), "17.4": (225, 186, 223, 201), "17.6": (225, 194, 222, 206), "17.7": (214, 191, 208, 201)}
SNOW = {(213, 232, 239), (178, 202, 210), (206, 213, 237), (154, 182, 197), (184, 206, 240), (171, 181, 201), (146, 173, 182)}
FALLEN = {"5.1": [(181, 187, 187, 196)], "5.2": [(214, 201, 230, 225), (201, 201, 208, 208)],
          "5.3": [(214, 212, 233, 237)], "5.4": [(222, 231, 232, 253), (174, 243, 180, 258)],
          "5.5": [(164, 230, 176, 252), (207, 225, 223, 248)]}       # where the antlers stick out from under his body
# branches beside or in front of his head, not above it
BRANCHES = {"3.0": [(191, 181, 200, 189)], "3.1": [(191, 188, 197, 199)], "3.2": [(157, 196, 167, 202), (198, 188, 204, 199)],
            "5.0": [(206, 180, 210, 190), (195, 183, 198, 188)], "7.0": [(172, 185, 183, 194)], "7.1": [(169, 185, 182, 193)],
            "11.4": [(200, 189, 207, 210)], "11.5": [(214, 193, 218, 198)], "11.6": [(214, 195, 224, 202)], "14.0": [(169, 187, 178, 191)],
            "14.3": [(160, 188, 176, 192), (199, 186, 207, 200)], "14.4": [(214, 193, 218, 199)], "14.5": [(214, 195, 224, 203)],
            "17.7": [(167, 186, 182, 194)]}


def antlers(key, plain, x, y, angle, view):
    """The pixels of the shaman's antlers: above his head, but not his staff, his arm or the snow that he throws."""
    box = [(i, j) for j in range(y - 42, y + 14) for i in range(x - 42, x + 43) if plain.solid(i, j)]
    if view == "e":
        return {p for p in box if any(l <= p[0] <= r and t <= p[1] <= b for l, t, r, b in FALLEN[key])
                and luma(plain.rgb(*p)) > 45 and plain.rgb(*p)[0] > plain.rgb(*p)[2] * 1.1}
    group, number = map(int, key.split("."))
    snow = {p for p in box if plain.rgb(*p) in SNOW} if group > 13 else set()
    snow |= {(i, j) for i, j in box if snow and min(plain.rgb(i, j)) > 205
             and sum((i + a, j + b) in snow for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)) > 2}

    def above(px, py):
        dx, dy = turned((0, 0), px - x, py - y, -angle)
        return (dx / 11) ** 2 + ((dy + 2) / 10) ** 2 > 1 and dy < -abs(dx + 4) * 0.12 - 2

    def cored(px, py):
        return all(plain.solid(px + a, py + b) for a, b in DISC)
    if key in STAFF:
        ax, ay, bx, by = STAFF[key]
        long = math.hypot(bx - ax, by - ay)
        line = [(ax + (bx - ax) * t / long, ay + (by - ay) * t / long) for t in range(int(long) + 1)]
        near = lambda px, py, far: min(math.hypot(px - i, py - j) for i, j in line) < far
        cores = [(ax + i, ay + j) for i in (-1, 0, 1) for j in (-1, 0, 1)] + [p for p in box if near(*p, 7) and cored(*p)]
        held = {p for p in box if near(*p, 2.4)}
    else:
        cores, held = [p for p in box if cored(*p) and not (above(*p) and 6 <= p[0] - x <= 18 and not view)], set()
    held |= {(i + a, j + b) for i, j in cores for a, b in DISC}
    beside = BRANCHES.get(key, ())
    found = {p for p in box if (above(*p) or any(l <= p[0] <= r and t <= p[1] <= b for l, t, r, b in beside)) and p not in held and p not in snow}
    if key in ("17.5", "17.6"):                    # the near antler is lost in the snow
        found = {p for p in found if p[0] < 194}
    return found


def shaman(key, layer, plain, ctx):
    """The curled horns of the argali in place of the antlers."""
    x, y, angle, view = ctx.at
    gone = antlers(key, plain, x, y, angle, view)
    for p in gone:
        layer.erase(*p)
    if gone:
        for part in parts_of({p for p in ((i, j) for i in range(x - 48, x + 49) for j in range(y - 52, y + 30)) if layer.solid(*p)}):
            if len(part) < 14 and any((i + a, j + b) in gone for i, j in part for a in (-1, 0, 1) for b in (-1, 0, 1)):
                for p in part:                     # a splinter of an antler
                    layer.erase(*p)
    if view != "e":
        im, pivot = pieces.ram_horn()
        layer.stamp(im, 1.0, angle, pivot, turned((x, y), -2, -4, angle), cover=0.4, tone=IVORY)


def mammoth(key, layer, plain, ctx):
    """A second pair of tusks, long and pointed forwards."""
    x, y, angle, view = ctx.at
    im, pivot = pieces.tinted(pieces.flip(spike()), (214, 188, 146), 0.6)
    if view == "f":
        left = pieces.flip((im, pivot))
        layer.stamp(im, 1.7, 60, pivot, turned((x, y), 8, 20, angle), cover=0.4, tone=IVORY)
        layer.stamp(left[0], 1.7, -60, left[1], turned((x, y), -12, 20, angle), cover=0.4, tone=IVORY)
        return
    layer.stamp(im, 1.7, angle + 52, pivot, turned((x, y), 6, 18, angle), behind=True, cover=0.4, tone=[v * 0.8 for v in IVORY])
    layer.stamp(im, 2.1, angle + 58, pivot, turned((x, y), -6, 25, angle), cover=0.4, tone=IVORY)


def jotunn(key, layer, plain, ctx):
    """The wings of his helmet are ice, and crystals grow on his shoulder."""
    x, y, angle, view = ctx.at
    wings = {}
    for i, j in pixels(plain, lambda r, g, b: r > b * 1.12, (x - 34, y - 42, x + 24, y + 2)):
        dx, dy = turned((0, 0), i - x, j - y, -angle)
        if dy < -4 - max(0, -dx - 8) * 0.2 and abs(dx + 4) < 24 and not (abs(dx) < 7 and dy > -9):
            wings[i, j] = luma(plain.rgb(i, j))
    ordered = sorted(wings.values()) or [1]
    low, high = ordered[len(ordered) // 12], ordered[-len(ordered) // 12]
    for p, l in wings.items():
        layer.put(*p, RAMPS["glacier"](max(0.0, min(1.0, (l - low) / (high - low + 1)))))
    im, pivot = crystals((140, 206, 238))
    root = x - 24 - max(angle, 0) * 0.7 - (8 if view == "b" else 0), y + 16       # always on the shoulder away from the axe
    layer.stamp(im, 0.75, angle - 24, pivot, root, behind=True, cover=0.4, tone=(50, 134, 240))


RAMPS["glacier"] = ramp((18, 52, 92), (44, 108, 160), (98, 172, 214), (170, 224, 244), (240, 252, 255))


def ram(key, layer, plain, ctx):
    """Horns of dark iron with brass rings, and a black mane."""
    horns = {p: luma(plain.rgb(*p)) for p in pixels(plain, lambda r, g, b: r > b * 1.18 and g > b * 1.05 and r > 70)}
    horns = {p: l for p, l in horns.items() if sum((p[0] + i, p[1] + j) in horns for i in (-1, 0, 1) for j in (-1, 0, 1)) > 3}
    if len(horns) < 40:
        return
    cx, cy = (sum(v) / len(horns) for v in zip(*horns))
    fleece = lambda x, y: layer.rgb(x, y) if (x, y) not in horns and (c := plain.rgb(x, y)) and c[2] > c[0] else None
    for y in range(int(cy) - 20, int(cy) + 48):
        for x in range(int(cx) - 26, int(cx) + 36):
            if c := fleece(x, y):
                far = math.hypot((x - cx - 4) / 25, (y - cy - 14) / 31) + 0.35 * (noise(x // 2, y // 5) - 0.5)
                if far < 1:
                    k = 0.36 + 0.64 * max(0.0, far - 0.75) * 4
                    layer.put(x, y, (c[0] * k, c[1] * k, c[2] * k * 1.08))
    for (x, y), l in horns.items():
        ring = math.degrees(math.atan2(y - cy, x - cx)) % 60 < 14
        t = min(1.0, l / 235)
        layer.put(x, y, RAMPS["brass" if ring else "iron"](t))


RAMPS["iron"] = ramp((10, 10, 12), (32, 33, 37), (62, 64, 70), (104, 107, 114), (176, 180, 188))
RAMPS["brass"] = ramp((22, 15, 9), (66, 48, 30), (112, 86, 54), (158, 128, 84), (206, 184, 140))


UNITS = {"halflingSharpshooter": sharpshooter, "saboteur": saboteur, "bastionArmadillo": armadillo, "guardianAutomaton": automaton,
         "duneDevourer": devourer, "duelist": duelist, "azureCouatl": couatl, "bulwarkDreadnought": dreadnought,
         "koboldGuard": kobold, "warRam": ram, "frostElf": frost_elf, "yetiBerserker": yeti, "warShaman": shaman, "ragingMammoth": mammoth,
         "glacierJotunn": jotunn}
