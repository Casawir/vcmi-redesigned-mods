"""The added elements of the other units of the new towns."""
import functools
import math

from . import pieces
from .engine import luma, noise, parts_of
from .units import RAMPS, burn, ramp


def turned(at, dx, dy, angle):
    """The point (dx, dy) off the anchor when the head is turned by `angle` degrees."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return round(at[0] + dx * c - dy * s), round(at[1] + dx * s + dy * c)


IVORY = (60, 142, 224)


def whaler(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = pieces.bull_horns()
    if view == "f":            # nearer to each other, or a gap shows between a horn and the helmet
        layer.stamp(im, 0.66, angle, pivot, (x, y - 2), behind=True, cover=0.35, tone=IVORY)
        return
    layer.stamp(im, 0.85, angle, pivot, turned((x, y), -3, -1 if angle < -30 else -3, angle), behind=True, cover=0.35, tone=IVORY)


def venom_cockatrice(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = pieces.ram_horn()
    if view in "fb" and view:
        left = pieces.flip((im, pivot))
        for one, side in ((im, pivot), -1), (left, 1):          # beside the eyes, not over them
            layer.stamp(one[0], 0.55, 0, one[1], (x + 8 * side, y - 9), cover=0.4, tone=IVORY)
        return
    layer.stamp(im, 0.72, angle - 10, pivot, turned((x, y), -2, -9, angle), cover=0.4, tone=IVORY)


def tribal_warrior(key, layer, plain, ctx):
    """A fan of long feathers behind his head, in the colours of his own cloak, light at the tips."""
    x, y, angle, view = ctx.at
    im, pivot = pieces.feather()
    fan = (-62, -31, 0, 31, 62) if view == "f" else (-112, -84, -56, -28, 0) if view != "b" else (-70, -35, 0, 35, 70)
    middle = turned((x, y), 0 if view == "f" else -2, 0, angle)
    for n, a in enumerate(fan):
        red = pieces.tinted((im, pivot), ((214, 40, 30), (236, 200, 150))[n % 2], 0.8)
        layer.stamp(red[0], 0.2, angle + a, pivot, turned(middle, 0, -2, angle + a), behind=True, cover=0.4, tone=CREST)


CREST = (52, 104, 190)


def fallen_valkyrie(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = pieces.wing()
    x, y = turned((x, y), 0, 16, angle)
    far = pieces.flip((im, pivot))
    if view == "d":         # lying: the wings are spread on the ground
        layer.stamp(far[0], 0.6, -72, far[1], (x + 4, y), behind=True, cover=0.4, tone=[v * 0.8 for v in RAVEN])
        layer.stamp(im, 0.66, 74, pivot, (x - 4, y), behind=True, cover=0.4, tone=RAVEN)
        return
    layer.stamp(far[0], 0.72, angle - 14, far[1], (x + 2, y), behind=True, cover=0.4, tone=[v * 0.8 for v in RAVEN])
    layer.stamp(im, 0.85, angle + 22, pivot, (x - 4, y), behind=True, cover=0.4, tone=RAVEN)


RAVEN = (14, 42, 112)


def arbiter(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = pieces.tinted(pieces.spread_wing(), (230, 196, 128))
    left = pieces.flip((im, pivot))
    out = layer.stamp(im, 1.25, 0, pivot, (x + 2, y + 16), behind=True, cover=0.4, tone=GOLD)
    out.update(layer.stamp(left[0], 1.45, 0, left[1], (x - 8, y + 16), behind=True, cover=0.4, tone=GOLD))
    for p in out:                       # the wings dissolve with the body
        if noise("dissolve", *p) > SOLID.get(key, 1) and not plain.solid(*p):
            layer.new.pop(p, None)


# how much of him is left while he vanishes when hit, and in the fire that hides him while he defends
SOLID = {"3.2": 0.75, "3.3": 0.5, "3.4": 0.2, "3.5": 0.45, "3.6": 0.7, "4.2": 0.45}


GOLD = (44, 120, 214)
UNITS = {"whaler": whaler, "venomCockatrice": venom_cockatrice, "tribalWarrior": tribal_warrior,
         "fallenValkyrie": fallen_valkyrie, "arbiter": arbiter}


PLUME = (80, 170, 232)


def heretic_hunter(key, layer, plain, ctx):
    """A pale feather stuck in the back of his hat band. The anchor is the back end of the band, and nothing is drawn over the hat."""
    x, y, angle, view = ctx.at
    im, pivot = pieces.tinted(pieces.feather(), (226, 214, 190), 0.85)
    layer.stamp(im, 0.17, angle - 48, pivot, (x + 2, y + 2), cover=0.4, tone=PLUME, keep=lambda i, j: i > x + 1 and j < y)


def three_headed_chimera(key, layer, plain, ctx):
    """Two more heads: his own, copied from the same picture, behind the first one and turned away."""
    from PIL import Image
    x, y, angle, view = ctx.at
    box = x - 30, y - 24, x + 26, y + 26
    im = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    for j in range(im.height):
        for i in range(im.width):
            c, was = layer.rgb(box[0] + i, box[1] + j), plain.rgb(box[0] + i, box[1] + j)
            # neck and head only, without the green breath
            if c and was[1] <= max(was[0], was[2]) * 1.25 and (i - 28) ** 2 / 26 ** 2 + (j - 24) ** 2 / 24 ** 2 < 1:
                im.putpixel((i, j), (*c, 255))
    pivot = 12, 30
    root = x - 18, y + 6
    layer.stamp(im, 0.88, -20, pivot, (root[0] - 3, root[1] - 18), behind=True, cover=0.4)
    layer.stamp(im, 0.88, 26, pivot, (root[0] + 2, root[1] + 14), behind=True, cover=0.4)


UNITS.update(hereticHunter=heretic_hunter, threeHeadedChimera=three_headed_chimera)


RAMPS.update(
    cold=ramp((8, 22, 66), (18, 66, 158), (36, 138, 224), (128, 214, 250), (240, 254, 255)),
    dusk=ramp((50, 22, 88), (74, 32, 128), (104, 48, 172), (160, 104, 226), (222, 192, 252)),
    holy=ramp((70, 60, 120), (112, 128, 214), (168, 200, 250), (232, 240, 255), (255, 255, 250)),
    fur=ramp((26, 17, 12), (58, 40, 28), (104, 76, 52), (158, 124, 88), (206, 178, 138)))


def pixels(plain, rule, box=None):
    x0, y0, x1, y1 = box or (0, 0, plain.w, plain.h)
    return {(x, y) for y in range(max(0, y0), min(plain.h, y1)) for x in range(max(0, x0), min(plain.w, x1))
            if (c := plain.rgb(x, y)) and rule(*c)}


#        blade centre x, y and its radius
BLADE = {"1.0": (185, 217, 11), "2.0": (185, 217, 11), "4.0": (186, 216, 11), "7.1": (183, 217, 11),
         "5.2": (149, 219, 9), "5.3": (152, 166, 9), "5.4": (172, 161, 7), "11.1": (216, 170, 9), "11.2": (147, 172, 9),
         "11.3": (254, 225, 9), "11.4": (243, 253, 11), "11.5": (221, 252, 9)}


def tormentor(key, layer, plain, ctx):
    """The blade of his axe is red-hot; its haft stays wood."""
    for p in pixels(plain, lambda r, g, b: 40 < r < 150 and g * 1.35 < r < g * 2.7):
        layer.put(*p, plain.rgb(*p))
    at = (*ctx.at[:2], 11) if ctx.small else BLADE.get(key)
    if not at and key not in ("0.4", "0.5", "0.6", "0.7", "1.1", "1.2", "7.0", "11.0", "11.6"):
        return
    x, y, r = at or (194, 211, 10)
    hidden = not at
    blade = {p for p in pixels(plain, lambda r, g, b: r - b > (9 if hidden else 3) and r < g * 1.4 and 42 < luma((r, g, b)),
                               (x - r, y - r, x + r + 1, y + r + 1)) if math.hypot(p[0] - x, p[1] - y) <= r}
    if key == "11.5":      # seen from behind, the steel is neutral grey here
        blade = pixels(plain, lambda r, g, b: 60 < luma((r, g, b)) < 150, (215, 246, 230, 261))
    around = lambda p: sum((p[0] + i, p[1] + j) in blade for i in (-1, 0, 1) for j in (-1, 0, 1))
    blade = {p for p in blade if around(p) > 3}
    blade |= {p for p in {(x + i, y + j) for x, y in blade for i in (-1, 0, 1) for j in (-1, 0, 1)}
              if around(p) > 5 and plain.solid(*p)}
    if not blade:
        return
    order = sorted(luma(plain.rgb(*p)) for p in blade)
    low, high = order[len(order) // 12], order[-len(order) // 12 - 1]
    group, number = map(int, key.split("."))
    if group in (5, 11) and not hidden:
        burn(layer, {p for p in blade if (p[0], p[1] - 1) not in blade}, 5, group * 7 + number, "fire", sway=1.6)
    for p in blade:
        t = (luma(plain.rgb(*p)) - low) / max(high - low, 1)
        layer.put(*p, RAMPS["fire"](max(0.0, min(1.0, 0.16 + 0.6 * t))))


def breathe_fire(layer, plain, phase):
    """The attack frames have a cloud of grey specks before the beak: those become fire."""
    solid = pixels(plain, lambda r, g, b: True)
    square = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    # the bird is the largest filled part; the dense middle of the cloud is a smaller one
    core = parts_of({p for p in solid if all((p[0] + i, p[1] + j) in solid for i, j in square)})[0]
    body = {(x + i, y + j) for x, y in core for i in range(-2, 3) for j in range(-2, 3)}
    middle = sum(x for x, _ in core) / len(core)
    specks = {p for p in solid - body if p[0] > middle and (c := plain.rgb(*p)) and max(c) - min(c) < 16 and 100 < c[1] < 180}
    for x, y in specks:
        layer.put(x, y, RAMPS["fire"](0.3 + 0.6 * noise(x, y + phase)))
    burn(layer, specks, 4, phase, "fire", sway=2.0, glow=0.9, behind=plain.solid)


def night_falcon(key, layer, plain, ctx):
    """Its wings, tail and crest burn, and it breathes fire when it attacks."""
    group, number = map(int, key.split("."))
    if group in (11, 12, 13):
        breathe_fire(layer, plain, group * 7 + number)
    violet = pixels(plain, lambda r, g, b: r > g * 1.35 and r > b * 2 and r > 60)
    violet = {p for p in violet if sum((p[0] + i, p[1] + j) in violet for i in (-1, 0, 1) for j in (-1, 0, 1)) > 4}
    if ctx.small:                      # the tail reaches the edge of the picture there
        violet = {(x, y) for x, y in violet if y < plain.h * 0.6}
    burn(layer, violet, 5 if ctx.small else 8, group * 7 + number, "fire", wind=-0.4, sway=3.0, gap=0.3, glow=0.74, fine=4.2,
         behind=plain.solid)


def obsidian_dragon(key, layer, plain, ctx):
    group, number = map(int, key.split("."))
    hot = pixels(plain, lambda r, g, b: r > 170 and g > 60 and r > b * 1.9)
    top = {(x, y) for x, y in hot if sum((x + i, y + j) in hot for i in (-1, 0, 1) for j in (-1, 0, 1)) > 3}
    # its breath and the final blast are left alone: only lava between scales burns
    scales = pixels(plain, lambda r, g, b: r < 100)
    top = {(x, y) for x, y in top if sum((x + i, y + j) in scales for i in range(-7, 8, 2) for j in range(-7, 8, 2)) > 9}
    # the hide is bright enough itself; the flames rise from it over the scales and the air
    hide = pixels(plain, lambda r, g, b: r > 95 and r > b * 1.9)
    burn(layer, top, 8, group * 7 + number, "ice", sway=3.0, gap=0.3, glow=0.95, fine=2.6, keep=lambda x, y: (x, y) in hide)


RAMPS["ice"] = ramp((6, 52, 66), (14, 104, 120), (34, 176, 200), (92, 232, 250), (206, 252, 255))


def exorcist(key, layer, plain, ctx):
    """The torch burns tall and white."""
    group, number = map(int, key.split("."))
    fire = pixels(plain, lambda r, g, b: r > 200 and g > 40 and b < 90 and r > g * 1.15 or r > 230 and g > 200 and b < 140)
    groups = []
    left = set(fire)
    while left:             # the torch is the patch of fire furthest up and to the right; its sparks are smaller
        patch, edge = set(), [left.pop()]
        while edge:
            x, y = edge.pop()
            patch.add((x, y))
            for q in [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                if q in left:
                    left.remove(q)
                    edge.append(q)
        foot = max(y for _, y in patch)
        across = [x for x, y in patch if y > foot - 2]
        middle = round(sum(across) / len(across))
        haft = sum(plain.solid(middle + i, foot + j) for i in (-2, -1, 0, 1, 2) for j in range(1, 7))
        if len(patch) > 2 and (haft > 13 or key in ("13.3", "13.5")):      # there it points forward
            groups.append(patch)
    if not groups:
        return
    patch = max(groups, key=lambda g: max(x for x, _ in g) - min(y for _, y in g))
    cx, cy = (sum(p[n] for p in patch) / len(patch) for n in (0, 1))
    if cy > min(y for y in range(plain.h) for x in range(plain.w) if plain.solid(x, y)) + 60:
        return
    torch = {p for p in fire if abs(p[0] - cx) < 6 and abs(p[1] - cy) < 7}
    for p in pixels(plain, lambda r, g, b: r > 130 and r > g * 2.4) - torch:     # the red firelight on his hood turns blue, his face does not
        layer.put(*p, [luma(plain.rgb(*p)) * k for k in (0.75, 1.0, 1.9)])
    for p in {p for p in fire if abs(p[0] - cx) < 14 and -34 < p[1] - cy < 9}:
        layer.put(*p, RAMPS["holy"](min(1.0, luma(plain.rgb(*p)) / 230)))
    burn(layer, torch | {(x + i, y) for x, y in torch for i in (-1, 1) if y > cy - 2}, 14, group * 7 + number, "holy", sway=2.6, fine=2.4, glow=0.96)


def ravenous_wendigo(key, layer, plain, ctx):
    """A bare skull with burning eyes instead of the furred face."""
    eye = pixels(plain, lambda r, g, b: b > 170 and b > r * 1.35 and b > g * 1.15)
    if not eye:
        return
    cx, cy = sum(p[0] for p in eye) / len(eye), sum(p[1] for p in eye) / len(eye)
    front = max(p[0] for p in eye) - min(p[0] for p in eye) > 4
    face = {}
    for y in range(int(cy) - 10, int(cy) + 13):
        for x in range(int(cx) - 13, int(cx) + 15):
            c = plain.rgb(x, y)
            if not c or c[0] > c[1] * 1.6 and c[0] > 60:       # the red mouth stays
                continue
            dx, dy = (x - cx) if front else (x - cx - 3), y - cy - 2
            d = (dx / (8 if front else 10)) ** 2 + (dy / (11 if front else 6.5)) ** 2
            if d < 1 - 0.25 * noise(x - round(cx), y - round(cy)):
                face[x, y] = luma(c)
    order = sorted(face.values())
    low, high = order[len(order) // 10], order[-len(order) // 10 - 1]
    for p, l in face.items():
        t = max(0.0, min(1.0, (l - low) / max(high - low, 1)))
        layer.put(*p, SKULL(t))
    for x, y in eye:
        for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if q in face:
                layer.put(*q, (34, 8, 6))
    for x, y in eye:
        layer.put(x, y, (255, 196, 60) if luma(plain.rgb(x, y)) > 130 else (236, 60, 16))


SKULL = ramp((34, 26, 20), (110, 94, 72), (182, 166, 134), (232, 222, 196), (255, 252, 238))
UNITS.update(tormentor=tormentor, nightFalcon=night_falcon, obsidianDragon=obsidian_dragon,
             exorcist=exorcist, ravenousWendigo=ravenous_wendigo)




def greenwood_archer(key, layer, plain, ctx):
    """A wreath of autumn leaves round his hood, behind the antlers."""
    x, y, angle, view = ctx.at
    if not ctx.small:
        for p in pixels(plain, lambda r, g, b: r > g * 1.05 and r > 90):      # skin, antlers and bow keep their colours
            layer.put(*p, plain.rgb(*p))
    reach = 7 if view == "f" else 6
    for (x0, x1), a, colour in (((34, 58), -78, (206, 86, 26)), ((56, 84), 78, (206, 86, 26)), ((8, 34), -40, (232, 150, 40)),
                                ((8, 34), 40, (232, 150, 40)), ((56, 84), 0, (222, 112, 30))):
        im, pivot = pieces.tinted(pieces.fronds(x0, x1), colour, 0.9)
        middle = turned((x, y), 0 if view == "f" else -2, -3, angle)
        layer.stamp(im, 0.36, angle + a, (pivot[0], 28), turned(middle, 0, -reach if abs(a) < 60 else 3 - reach, angle + a), behind=True, cover=0.4, tone=LEAF)


LEAF = (46, 100, 186)


#        the highest point of his back x, y where his fist or a flying stone is higher
BACK = {"5.3": (210, 168), "5.4": (214, 179), "5.5": (204, 203), "11.3": (214, 151), "11.4": (217, 155), "11.5": (227, 159),
        "11.6": (233, 161), "12.3": (214, 151), "12.4": (219, 156), "12.5": (231, 160), "13.1": (208, 149),
        "13.2": (216, 151), "13.3": (219, 155), "13.4": (230, 161)}


def moss_colossus(key, layer, plain, ctx):
    """Ferns grow on his back."""
    if key in BACK:
        middle, top = BACK[key]
    else:
        top = min(y for y in range(plain.h) for x in range(plain.w) if plain.solid(x, y))
        middle = 0
    roof = {}
    for x in range(plain.w):
        for y in range(top, plain.h):
            if plain.solid(x, y):
                roof[x] = y
                break
    if not middle:
        peak = [x for x, y in roof.items() if y <= top + 9]
        middle = round(sum(peak) / len(peak))
    heap = key in ("5.5", "5.6", "5.7", "5.8")          # a pile of stones: what is left of them lies on it
    for (x0, x1), dx, a, size in (((8, 34), -17, -24, 0.46), ((56, 84), 15, 22, 0.42), ((34, 58), -2, 0, 0.5)):
        if heap:
            a, size = a * 3.2 or -70, size * 0.8
        x = middle + dx
        if x in roof and roof[x] < top + 40:
            im, pivot = pieces.fronds(x0, x1)
            layer.stamp(im, size, a, pivot, (x, roof[x] + 4), behind=not heap, cover=0.4, tone=FERN)


FERN = (30, 78, 170)


@functools.lru_cache(maxsize=None)
def hood(pose):
    """The pointed hood of the same town's executioner, in sackcloth, with a slit for the eyes."""
    im = pieces.cut(pose("tormentor", 2, 0), (184, 182, 203, 204),
                    lambda x, y, c: x < 202 and (y < 197 or 190 <= x and y < 203 - (x < 194) * 2))
    im, _ = pieces.tinted((im, None), (206, 176, 122))
    for x, y in ((12, 11), (13, 11), (14, 11), (15, 11), (14, 12)):
        if im.getpixel((x, y))[3]:
            im.putpixel((x, y), (24, 16, 10, 255))
    return im, (10, 12)


def flagellant(key, layer, plain, ctx):
    x, y, angle, view = ctx.at
    im, pivot = hood(ctx.pose)
    layer.stamp(im, 1.02, angle, pivot, (x, y), cover=0.4, tone=SACK)


SACK = (56, 116, 186)
UNITS.update(flagellant=flagellant, greenwoodArcher=greenwood_archer, mossColossus=moss_colossus)
