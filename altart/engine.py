"""Adds painted elements to the frames of a creature DEF and writes a DEF again.

A frame is edited as a `Layer`: palette indices of the recoloured sprite plus new RGB pixels.
finish() merges the least visible colours of the 256-colour palette to make room for the new ones,
and repairs the yellow selection outline around the changed silhouette.
"""
import math
import zlib
from collections import Counter

from PIL import Image

from . import defio

EMPTY, OUTLINE = (0, 1, 4, 5, 6, 7), 5   # transparent, shadows, selection outline


def visible(palette):
    """The colours of a palette as RGBA. Some mods paint with entries 2 and 3, which the game keeps for a pink that is never seen."""
    return [(*c, 255) if i > 7 or i in (2, 3) and not (c[0] > 200 and c[2] > 200 and c[1] < 180) else (0, 0, 0, 0) for i, c in enumerate(palette)]


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def noise(*key):
    """Repeatable value in [0, 1): the same frame gets the same picture on every run."""
    return zlib.crc32(repr(key).encode()) / 2 ** 32


def parts_of(points):
    """The connected parts of a set of pixels, the largest first."""
    points, out = set(points), []
    while points:
        todo, one = [points.pop()], set()
        while todo:
            x, y = todo.pop()
            one.add((x, y))
            for p in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if p in points:
                    points.remove(p)
                    todo.append(p)
        out.append(one)
    return sorted(out, key=len, reverse=True)


class Layer:
    def __init__(self, w, h, px, palette):
        self.w, self.h, self.px, self.palette, self.new = w, h, px, palette, {}
        self.changed, self.shaded = set(), set()

    def solid(self, x, y):
        return (x, y) in self.new or (0 <= x < self.w and 0 <= y < self.h
                                      and self.px[y * self.w + x] not in EMPTY)

    def rgb(self, x, y):
        if (x, y) in self.new:
            return self.new[x, y]
        return self.palette[self.px[y * self.w + x]] if self.solid(x, y) else None

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.new[x, y] = tuple(max(0, min(255, round(c))) for c in colour)
            self.changed.add((x, y))

    def erase(self, x, y):
        self.new.pop((x, y), None)
        self.px[y * self.w + x] = 0
        self.changed.add((x, y))

    def contact(self, drawn, dark=0.55):
        """The unit's own pixels just below and left of the element lie in its shadow."""
        for x, y in drawn:
            for p in ((x - 1, y), (x, y + 1), (x - 1, y + 1)):
                if p not in drawn and p not in self.shaded and (c := self.rgb(*p)):
                    self.shaded.add(p); self.put(*p, [v * dark for v in c])

    def stamp(self, image, scale, angle, pivot, at, squash=1.0, shade=True, behind=False, keep=None, cover=0.5, tone=None):
        """Draw `image` with its `pivot` on `at`, turned by `angle` degrees and shrunk, sampling every
        output pixel 25 times. `squash` shortens it along its height, as when it points at the viewer.
        The light stays at the upper right whatever the angle: measured on the units, whose outer pixels are
        brighter at the top and right than at the bottom and left. `tone`: dark, middle and bright luma to
        move the picture to, taken from the unit's own material, the same for every frame."""
        src, (iw, ih) = image.load(), image.size
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        reach = math.hypot(iw, ih) * scale + 2
        out = {}
        for y in range(int(at[1] - reach), int(at[1] + reach) + 1):
            for x in range(int(at[0] - reach), int(at[0] + reach) + 1):
                total, hit = [0.0, 0.0, 0.0], 0
                for j in range(5):
                    for i in range(5):
                        dx, dy = x + (i - 2) / 5 - at[0], y + (j - 2) / 5 - at[1]
                        u = (dx * c + dy * s) / scale + pivot[0]
                        v = (-dx * s + dy * c) / (scale * squash) + pivot[1]
                        if 0 <= u < iw and 0 <= v < ih and (p := src[int(u), int(v)])[3] > 127:
                            hit += 1
                            for n in range(3):
                                total[n] += p[n]
                if hit > 25 * cover:
                    out[x, y] = [t / hit for t in total]
        ordered = sorted(luma(c) for c in out.values()) or [1]
        marks = [ordered[int(len(ordered) * t)] for t in (0.1, 0.5, 0.93)]
        drawn = set()
        for (x, y), colour in out.items():
            if behind and self.solid(x, y) or keep and keep(x, y):
                continue
            light = ((x - at[0]) - (y - at[1])) / (1.4 * reach)       # -1 lower left ... 1 upper right
            if tone:
                l = luma(colour)
                colour = [v * bend(l, marks, tone) / max(l, 1) for v in colour]
            k = 1 + 0.16 * light
            if shade:
                k *= edge(out, x, y)
            self.put(x, y, [v * k for v in colour])
            drawn.add((x, y))
        if not behind:
            self.contact(drawn)
        return out


class Frame(Layer):
    """A frame kept as an RGBA picture, for animations made of PNG files."""

    def __init__(self, image):
        self.image, (self.w, self.h) = image.convert("RGBA"), image.size
        self.new, self.changed, self.shaded = {}, set(), set()

    def solid(self, x, y):
        return (x, y) in self.new or (0 <= x < self.w and 0 <= y < self.h and self.image.getpixel((x, y))[3] > 200)

    def rgb(self, x, y):
        if (x, y) in self.new:
            return self.new[x, y]
        return self.image.getpixel((x, y))[:3] if self.solid(x, y) else None

    def result(self):
        out = self.image.copy()
        for p, c in self.new.items():
            out.putpixel(p, (*c, 255))
        return out


def bend(l, marks, tone):
    """Piecewise straight curve through (0, 0), (marks, tone) and (255, 255)."""
    x0 = y0 = 0.0
    for x1, y1 in (*zip(marks, tone), (256, 255)):
        if l <= x1 or x1 == 256:
            return y0 + (y1 - y0) * (l - x0) / max(x1 - x0, 1)
        x0, y0 = x1, max(y0, y1)


def edge(shape, x, y):
    """One outer line for every added element: near black where the light does not reach, thin elsewhere."""
    low = (x, y + 1) not in shape or (x - 1, y) not in shape
    high = (x, y - 1) not in shape or (x + 1, y) not in shape
    return 0.38 if low and not high else 0.62 if low else 0.86 if high else 1.0


def no_outline(px, palette):
    """The same pixels without palette entry 5. A map figure has no selection outline, yet mend_outline() would draw one round
    the change wherever the figure uses that entry for a colour of its own."""
    same = min(range(8, 256), key=lambda i: sum((a - b) ** 2 for a, b in zip(palette[i], palette[5])))
    return bytearray(px.replace(b"\5", bytes([same])))


def finish(sprite, layers, slots=48):
    """Write the layers back into a DEF. `slots` palette entries are taken over by the new colours."""
    pal = settle(sprite["palette"], layers, slots)
    frames = {off: (layer.w, layer.h, layer.px) for off, layer in layers.items()}
    return defio.write_def(dict(sprite, palette=pal, frames=frames))


def settle(palette, layers, slots=48):
    """Turn the new pixels of the layers into indices of one palette, and return that palette."""
    pal = list(palette)
    use = Counter()
    for layer in layers.values():
        use.update(layer.px)
    new = Counter()
    for layer in layers.values():
        new.update(layer.new.values())
    if new:
        # replace a colour by its nearest neighbour where that changes the picture least
        alive = [i for i in range(256) if i > 7]     # the first eight have their own meaning in the game
        gone = {}
        dist = lambda a, b: sum((p - q) ** 2 for p, q in zip(pal[a], pal[b]))
        near = {a: min(((dist(a, b), b) for b in alive if b != a)) for a in alive}
        while len(gone) < slots:
            a = min(near, key=lambda i: use[i] * near[i][0] + near[i][0] * 0.01)
            b = near.pop(a)[1]
            gone[a] = b
            use[b] += use[a]
            for k, (_, t) in list(near.items()):
                if t == a:
                    near[k] = min((dist(k, m), m) for m in near if m != k)
        def follow(i):
            while i in gone:
                i = gone[i]
            return i
        move = bytes(follow(i) for i in range(256))
        for layer in layers.values():
            layer.px = bytearray(layer.px.translate(move))
        strip = Image.new("RGB", (sum(new.values()), 1))
        strip.putdata([c for c, n in new.items() for _ in range(n)])
        quant = strip.quantize(slots, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:3 * slots]
        fresh = [tuple(quant[i:i + 3]) for i in range(0, len(quant), 3)]
        for i, colour in zip(gone, fresh):
            pal[i] = colour
        usable = [i for i in range(256) if i > 7]
        index = {c: min(usable, key=lambda i: sum((p - q) ** 2 for p, q in zip(pal[i], c))) for c in new}
        for layer in layers.values():
            for (x, y), c in layer.new.items():
                layer.px[y * layer.w + x] = index[c]
    for layer in layers.values():
        mend_outline(layer)
    return pal


SLOPE = 0.33      # height of a shadow for each pixel of the unit's height: measured on units of five towns


def silhouette(layer):
    return {(x, y) for y in range(layer.h) for x in range(layer.w) if layer.solid(x, y)}


def fallen(shape, ground):
    """Where the shadow of `shape` lies: straight behind it, a third as high."""
    return {(x, round(ground - SLOPE * (ground - y + part))) for x, y in shape if y <= ground for part in (0, 0.5)}


def recast(layer, before):
    """Make the shadow on the ground follow a silhouette that has changed. before: silhouette() of the unmodified frame."""
    dark = {(i % layer.w, i // layer.w) for i, v in enumerate(layer.px) if v in (1, 4, 6, 7)}
    now = silhouette(layer)
    if not dark or not before or now == before:
        return
    feet = max(y for _, y in before)

    def likeness(ground):
        shade = fallen(before, ground) - before
        return len(shade & dark) / max(len(shade | dark), 1)
    ground = max(range(feet - 20, feet + 1), key=likeness)
    if likeness(ground) < 0.45:
        return
    shade = fallen(now, ground)
    wide = {(x + i, y) for x, y in shade for i in (-1, 0, 1)}
    for x, y in (fallen(before, ground) & dark) - wide - now:
        layer.px[y * layer.w + x] = 0
        layer.changed.add((x, y))
    fresh = {(x, y) for x, y in shade - fallen(before, ground) - now
             if 0 <= x < layer.w and 0 <= y < layer.h and layer.px[y * layer.w + x] in (0, 5)}
    for x, y in fresh:
        inside = all((x + i, y + j) in shade | dark | now for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        layer.px[y * layer.w + x] = 4 if inside else 1
        layer.changed.add((x, y))


def mend_outline(layer):
    w, h, px = layer.w, layer.h, layer.px
    if OUTLINE not in px or not layer.changed:
        return  # only some groups carry the outline
    solid = lambda x, y: 0 <= x < w and 0 <= y < h and px[y * w + x] not in EMPTY
    for x, y in {(x + i, y + j) for x, y in layer.changed for i in (-1, 0, 1) for j in (-1, 0, 1)}:
        if not (0 <= x < w and 0 <= y < h) or solid(x, y):
            continue
        edge = any(solid(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
        now = px[y * w + x]
        if edge:
            px[y * w + x] = {0: 5, 4: 6, 1: 7}.get(now, now)
        else:
            px[y * w + x] = {5: 0, 6: 4, 7: 1}.get(now, now)
