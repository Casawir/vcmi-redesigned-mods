"""The Soul Eater of the Asylum and the two units it is related to, drawn from nothing: no picture of the game or of a mod
is used.

A unit is a small 3D figure (robe, skull, bony arms, claws) that is posed and rendered for every frame, as the game's own
units were. It replaces the town's Apparition (base) and Will-o'-the-Wisp (upgrade), whose pictures are the game's Wraith
under a layer of flame noise, and our Soul Eater (alternative upgrade).

picture() is the way in. Order of the file: rasteriser, figure, units, poses, files.
"""
import io
import math
import multiprocessing
import random
from collections import Counter

from PIL import Image, ImageFilter

from . import defio

# ----------------------------------------------------------------------------------- the rasteriser
SS = 3                                   # samples per pixel, each way
TILT = math.radians(20)                  # how far the camera of a battle looks down
CT, ST = math.cos(TILT), math.sin(TILT)

_r = random.Random(7)                    # the same figure on every run
_N = [[_r.random() for _ in range(64)] for _ in range(64)]


def noise(x, y, wrap=64):
    """Smooth value noise in [0, 1); `wrap` cells in x make a closed ring."""
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, r0, r1 = i % wrap % 64, (i + 1) % wrap % 64, _N[j % 64], _N[(j + 1) % 64]
    return (r0[a] * (1 - fx) + r0[b] * fx) * (1 - fy) + (r1[a] * (1 - fx) + r1[b] * fx) * fy


def add(a, b, k=1.0): return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def mix(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))


def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def turn(v, axis, deg):
    """Rodrigues' rotation of v about a unit axis."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, d = cross(axis, v), dot(axis, v) * (1 - c)
    return tuple(v[i] * c + x[i] * s + axis[i] * d for i in range(3))


def spline(points, t):
    """Catmull-Rom through points of any dimension, t in [0, 1]."""
    n = len(points) - 1
    k = min(int(t * n), n - 1)
    f = t * n - k
    p0, p1, p2, p3 = points[max(k - 1, 0)], points[k], points[k + 1], points[min(k + 2, n)]
    return tuple(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


class Grid:
    """A surface given by rows of points. uv: rows of (u, v); mat: Material; cut(u, v) -> True where the cloth is torn away."""

    def __init__(self, rows, mat, uv=None, closed=True, cut=None, glow=None):
        self.rows, self.mat, self.closed, self.cut = rows, mat, closed, cut
        nv, nu = len(rows), len(rows[0])
        self.uv = uv or [[(i / nu, j / (nv - 1)) for i in range(nu + 1)] for j in range(nv)]
        if closed:
            for r in rows:
                r.append(r[0])


class Scene:
    def __init__(self):
        self.grids, self.lights = [], []

    def add(self, *a, **k):
        g = Grid(*a, **k)
        self.grids.append(g)
        return g

    # --- shapes
    def tube(self, path, radii, mat, nu=8, flat=1.0, up=(0, 0, 1), uv=None, cut=None):
        """path: points; radii along it; flat: thickness across `up`."""
        rows, n = [], len(path)
        for j, p in enumerate(path):
            t = unit(sub(path[min(j + 1, n - 1)], path[max(j - 1, 0)]))
            a = unit(cross(up, t)) if abs(dot(up, t)) < 0.98 else unit(cross((1, 0.1, 0), t))
            b = cross(t, a)
            r = radii[j]
            rows.append([add(add(p, a, r * math.cos(k * math.tau / nu)), b, r * flat * math.sin(k * math.tau / nu)) for k in range(nu)])
        return self.add(rows, mat, uv=uv, cut=cut)

    def ball(self, centre, axes, mat, nu=12, nv=8, shape=None, uv=None):
        """axes: three vectors (right, up, forward) with their lengths; shape(r, u, f) -> the moved point on the unit ball."""
        rows, uvs = [], []
        for j in range(nv + 1):
            th = math.pi * j / nv
            row, ur = [], []
            for i in range(nu + 1):
                ph = math.tau * i / nu
                q = (math.sin(th) * math.sin(ph), math.cos(th), math.sin(th) * math.cos(ph))
                if shape:
                    q = shape(*q)
                row.append(add(add(add(centre, axes[0], q[0]), axes[1], q[1]), axes[2], q[2]))
                ur.append((q[0], q[1], q[2]) if uv is None else uv(*q))
            rows.append(row)
            uvs.append(ur)
        return self.add(rows, mat, uv=uvs, closed=False)


def project(p):
    return p[0], -(p[1] * CT) + p[2] * ST, p[1] * ST + p[2] * CT


def raster(w, h, ox, oy, k, grids, view=project, deferred=True):
    """Depth buffer and, for each sample, what is needed to shade it."""
    zb, gb = [-1e9] * (w * h), [None] * (w * h)
    for g in grids:
        rows, uv, cut = g.rows, g.uv, g.cut
        nv, nu = len(rows), len(rows[0])
        pts = [[view(p) for p in r] for r in rows]
        scr = [[(ox + q[0] * k, oy + q[1] * k, q[2] * k) for q in r] for r in pts]
        if deferred:
            nor = []
            for j in range(nv):
                line = []
                for i in range(nu):
                    ia, ib = (i - 1, i + 1) if 0 < i < nu - 1 else ((nu - 2, 1) if g.closed else (max(i - 1, 0), min(i + 1, nu - 1)))
                    a = sub(rows[j][ib], rows[j][ia])
                    b = sub(rows[min(j + 1, nv - 1)][i], rows[max(j - 1, 0)][i])
                    line.append(unit(cross(a, b)))
                nor.append(line)
        for j in range(nv - 1):
            for i in range(nu - 1):
                quad = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
                for tri in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = (scr[a][b] for a, b in tri)
                    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                    if abs(area) < 1e-6:
                        continue
                    ya, yb = max(0, math.ceil(min(y0, y1, y2) - 0.5)), min(h - 1, math.floor(max(y0, y1, y2) - 0.5))
                    xa, xb = max(0, math.ceil(min(x0, x1, x2) - 0.5)), min(w - 1, math.floor(max(x0, x1, x2) - 0.5))
                    if ya > yb or xa > xb:
                        continue
                    if cut:
                        t0, t1, t2 = (uv[a][b] for a, b in tri)
                    if deferred:
                        rec = (g, tri[0], tri[1], tri[2], nor)
                    inv = 1 / area
                    dx1, dx2 = (y2 - y0) * inv, (y0 - y1) * inv         # d(w1)/dx, d(w2)/dx
                    for y in range(ya, yb + 1):
                        py = y + 0.5
                        px = xa + 0.5
                        w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) * inv
                        w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) * inv
                        at = y * w + xa
                        for _ in range(xa, xb + 1):
                            if w1 >= -1e-9 and w2 >= -1e-9 and w1 + w2 <= 1.0000001:
                                z = z0 + w1 * (z1 - z0) + w2 * (z2 - z0)
                                if z > zb[at] and not (cut and cut(t0[0] + w1 * (t1[0] - t0[0]) + w2 * (t2[0] - t0[0]),
                                                                    t0[1] + w1 * (t1[1] - t0[1]) + w2 * (t2[1] - t0[1]))):
                                    zb[at] = z
                                    if deferred:
                                        gb[at] = (rec, w1, w2)
                                    else:
                                        gb[at] = 1
                            w1 += dx1
                            w2 += dx2
                            at += 1
    return zb, gb


KEY = unit((0.52, 0.80, 0.62))          # the light, upper right and in front, as on the game's units


def _basis():
    r = unit(cross((0, 1, 0), KEY))
    return r, cross(KEY, r)


_LR, _LU = _basis()


def from_light(p):
    return dot(p, _LR), -dot(p, _LU), dot(p, KEY)


def render(scene, w, h, ox, oy, scale=1.0, detail=1.0):
    """-> dict {(x, y): (r, g, b)} on a canvas of w x h whose point (ox, oy) shows the origin of the scene."""
    W, H, k = w * SS, h * SS, scale * SS
    zb, gb = raster(W, H, ox * SS, oy * SS, k, scene.grids)
    hit = [i for i in range(W * H) if gb[i]]
    if not hit:
        return {}
    # shadow map, half as fine
    lk = scale * SS * 0.5
    lw, lh = int(260 * lk), int(260 * lk)
    solid = [g for g in scene.grids if not g.mat.light]
    lz, _ = raster(lw, lh, lw / 2, lh * 0.72, lk, solid, from_light, False)
    # how deep a sample lies below its surroundings
    lo = min(zb[i] for i in hit)
    hi = max(zb[i] for i in hit)
    f = 254 / max(hi - lo, 1)
    dep = Image.frombytes("L", (W, H), bytes(int((zb[i] - lo) * f) + 1 if gb[i] else 0 for i in range(W * H)))
    mask = dep.point(lambda v: 255 if v else 0)
    occ = []
    for r in (2.2 * k, 5.0 * k):
        a = dep.filter(ImageFilter.BoxBlur(r / 2)).tobytes()
        m = mask.filter(ImageFilter.BoxBlur(r / 2)).tobytes()
        occ.append((a, m, r))
    out = {}
    for i in hit:
        (g, a, b, c, nor), w1, w2 = gb[i]
        w0 = 1 - w1 - w2
        na, nb, nc = nor[a[0]][a[1]], nor[b[0]][b[1]], nor[c[0]][c[1]]
        n = (na[0] * w0 + nb[0] * w1 + nc[0] * w2, na[1] * w0 + nb[1] * w1 + nc[1] * w2, na[2] * w0 + nb[2] * w1 + nc[2] * w2)
        n = unit(n)
        face = n[1] * ST + n[2] * CT
        ta, tb, tc = g.uv[a[0]][a[1]], g.uv[b[0]][b[1]], g.uv[c[0]][c[1]]
        uv = [p * w0 + q * w1 + r * w2 for p, q, r in zip(ta, tb, tc)]
        pa, pb, pc = g.rows[a[0]][a[1]], g.rows[b[0]][b[1]], g.rows[c[0]][c[1]]
        pos = (pa[0] * w0 + pb[0] * w1 + pc[0] * w2, pa[1] * w0 + pb[1] * w1 + pc[1] * w2, pa[2] * w0 + pb[2] * w1 + pc[2] * w2)
        back = face * g.mat.side < 0
        if face < 0:
            n, face = (-n[0], -n[1], -n[2]), -face
        ao = 1.0
        for am, mm, r in occ:
            if mm[i]:
                d = (am[i] * 255 / mm[i] - dep_at(zb[i], lo, f)) / f
                ao -= max(0.0, min(0.42, d / r * 0.9))
        lit = max(0.0, dot(n, KEY))
        q = from_light(pos)
        lx, ly, ld = int(lw / 2 + q[0] * lk), int(lh * 0.72 + q[1] * lk), q[2] * lk
        if 0 <= lx < lw and 0 <= ly < lh:
            dark = 0
            for sx, sy in TAPS:
                p = (ly + sy) * lw + lx + sx
                if 0 <= p < len(lz) and lz[p] > ld + 1.5 * lk + 0.5:
                    dark += 1
            lit *= 1 - 0.85 * dark / len(TAPS)
        out[i] = g.mat.shade(uv, n, face, lit, ao, back, pos, scene.lights)
    return shrink(out, w, h, W)


TAPS = [(i, j) for i in (-2, 0, 2) for j in (-2, 0, 2)] + [(1, 1), (-1, 1), (1, -1), (-1, -1)]


def dep_at(z, lo, f):
    return (z - lo) * f + 1


def shrink(samples, w, h, W, least=4):
    px = {}
    for i, c in samples.items():
        p = (i % W // SS, i // W // SS)
        s = px.setdefault(p, [0.0, 0.0, 0.0, 0])
        s[0] += c[0]; s[1] += c[1]; s[2] += c[2]; s[3] += 1
    return {p: (s[0] / s[3], s[1] / s[3], s[2] / s[3]) for p, s in px.items() if s[3] >= least}


class Material:
    """ramp: colours from shadow to highlight; tex(uv) -> factor of the brightness."""

    def __init__(self, ramp, tex=None, ambient=0.24, diffuse=0.95, shine=0.0, power=18, inside=0.35, side=1, light=False, rim=0.0, spirit=None):
        self.spirit = spirit              # (ramp, from, to): the cloth turns into cold fire between these heights
        self.ramp, self.tex, self.ambient, self.diffuse = ramp, tex, ambient, diffuse
        self.shine, self.power, self.inside, self.side, self.light, self.rim = shine, power, inside, side, light, rim

    def shade(self, uv, n, face, lit, ao, back, pos, lights):
        if self.light:
            v = (0.35 + 0.75 * face) if self.tex is None else self.tex(uv, face)
            return self.colour(v)
        fill = 0.5 + 0.5 * n[1]
        v = (self.ambient * (0.6 + 0.8 * fill) + self.diffuse * lit) * max(0.12, ao)
        if self.rim:
            v += self.rim * (1 - face) ** 3 * ao
        if back:
            v *= self.inside
        if self.tex:
            v *= self.tex(uv)
        if self.shine:
            half = unit(add(KEY, (0, ST, CT)))
            v += self.shine * max(0.0, dot(n, half)) ** self.power * (lit > 0.05)
        r, g, b = self.colour(v)
        if self.spirit:
            hot, start, end = self.spirit
            m = noise(uv[0] * 16, uv[1] * 9)
            w = max(0.0, min(1.0, (uv[1] - start) / (end - start) + 0.7 * (m - 0.5)))
            e = max(0.0, min(0.999, 0.15 + 0.75 * m * face + 0.55 * (noise(uv[0] * 40, uv[1] * 14) - 0.4))) * (0.35 if back else 1)
            i = e * (len(hot) - 1)
            p, q, i = hot[int(i)], hot[int(i) + 1], i % 1
            r, g, b = (o * (1 - w) + (x + (y - x) * i) * w for o, x, y in zip((r, g, b), p, q))
        for at, tint, reach in lights:
            d = sub(at, pos)
            far = math.sqrt(dot(d, d)) or 1
            s = max(0.0, 0.25 + 0.75 * dot(n, d) / far) * max(0.0, 1 - far / reach) ** 1.5
            if back:
                s *= 0.8
            r, g, b = r + tint[0] * s, g + tint[1] * s, b + tint[2] * s
        return min(r, 255), min(g, 255), min(b, 255)

    def colour(self, v):
        v = max(0.0, min(0.9999, v)) * (len(self.ramp) - 1)
        i = int(v)
        a, b, t = self.ramp[i], self.ramp[i + 1], v - i
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


# ----------------------------------------------------------------------------------- the figure
UP = (0, 1, 0)


def cloth(ramp_, weave=0.22, seed=0, **k):
    """Worn cloth: streaks down the folds, and a grain as fine as the pixels."""
    def tex(uv):
        u, v = uv[0], uv[1]
        s = noise(u * 46 + seed, v * 5 + seed) - 0.5
        g = noise(u * 90 + seed * 3, v * 60) - 0.5
        b = noise(u * 9 + seed * 5, v * 7 + 3) - 0.5
        return 1 + weave * (1.1 * s + 0.9 * g + 1.2 * b)
    return Material(ramp_, tex, **k)


def teeth(cells, depth, seed, end=1.0, thin=0.8):
    """Torn hem: every cell of the ring ends in a point, each at its own height."""
    def cut(u, v):
        x = u * cells + 0.5 * noise(v * 7 + seed, seed)
        c = math.floor(x)
        far = abs(x - c - 0.5) * 2
        long = noise(c * 0.77 + seed, seed * 1.7 + 0.5) * 0.75
        return v > end - depth * (long + (1 - long) * far ** thin * 0.9)
    return cut


def bone_tex(seed=0, amount=0.3):
    def tex(uv):
        return 1 + amount * (noise(uv[0] * 9 + seed, uv[1] * 9 + 5) - 0.5) + amount * 0.7 * (noise(uv[0] * 23, uv[1] * 23 + seed) - 0.5)
    return tex


class Fig:
    """spec: the unit; pose: what it does. Local axes: x forward, y up, z to its right."""

    def __init__(self, spec, pose):
        self.s, self.p, self.scene = spec, pose, Scene()
        a = math.radians(pose.get("yaw", 32))
        self.c_, self.s_ = math.cos(a), math.sin(a)
        self.at = pose.get("at", (0, 0, 0))
        self.build()

    def w(self, p):
        """local -> world"""
        return (p[0] * self.c_ - p[2] * self.s_ + self.at[0], p[1] + self.at[1], p[0] * self.s_ + p[2] * self.c_ + self.at[2])

    def d(self, v):
        return (v[0] * self.c_ - v[2] * self.s_, v[1], v[0] * self.s_ + v[2] * self.c_)

    def floor(self, y):
        """Cloth does not hang into the ground."""
        return y if y > 1.5 else 1.5 - 0.15 * (1.5 - y)

    def loft(self, path, radii, mat, rows=30, nu=44, folds=None, cut=None, squareness=0.0):
        """A robe around a path in the body's own plane. folds(phi in 0..1, v) -> factor of the radius."""
        out = []
        for j in range(rows + 1):
            v = j / rows
            c = spline(path, v)
            t = unit(sub(spline(path, min(v + 0.02, 1)), spline(path, max(v - 0.02, 0))))
            ra, rb = spline(radii, v)
            rb *= self.p.get("flat", 1.0)
            side = unit(sub((0, 0, 1), tuple(t[2] * q for q in t)))
            front = cross(side, t)
            if front[0] < 0 and abs(t[1]) > 0.3:
                front = tuple(-q for q in front)
            row = []
            for i in range(nu):
                ph = math.tau * i / nu
                k = folds(i / nu, v) if folds else 1
                p = add(add(c, side, max(ra, 0.05) * k * math.sin(ph)), front, max(rb, 0.05) * k * math.cos(ph))
                row.append(self.w(p))
            out.append(row)
        return self.scene.add(out, mat, cut=cut)

    def build(self):
        s, p = self.s, self.p
        sp = p["spine"]                                       # neck, chest, waist, hip, thigh, tail, tip
        t = p.get("t", 0.0)                                   # phase of the waving cloth
        neck, chest = sp[0], sp[1]
        self.neck, self.chest = neck, chest
        fold = s.get("fold", 0.26)

        def folds(cells, amount, seed, start=0.1):
            def f(u, v):
                a = amount * min(1, max(0, (v - start) * 2.2))
                x = u * cells + 0.8 * math.sin(v * 5 + t * math.tau + seed)
                n = 1 - abs(2 * noise(x, v * 2.2 + seed + 0.6 * math.sin(t * math.tau), cells) - 1)
                return 1 + a * (n - 0.45) * 2
            return f
        body = s["body"]
        lower = s.get("radii", ((4.2, 4), (9.0, 6.2), (6.2, 5.0), (8.0, 6.6), (8.2, 7.2), (6.0, 5.6), (2.0, 2.0)))
        self.loft(sp, lower, body, rows=44, nu=56, folds=folds(s.get('cells', 9), fold, 3), cut=teeth(11, s.get("tear", 0.42), 3.3))
        # hanging strips
        for n in range(s.get("strips", 9)):
            self.strip(n, sp, lower, t)
        if s.get("mantle"):
            mid = mix(chest, sp[2], 0.55)
            top = add(neck, (0.4, 2.2, 0))
            self.loft([top, mix(neck, chest, 0.35), mix(neck, chest, 0.95), mid],
                      s.get('mantle_r', ((4.4, 4.2), (9.6, 6.4), (13.2, 8.4), (13.6, 9.6))), s["mantle"], rows=20, nu=56,
                      folds=folds(15, 0.2, 8, 0.2), cut=teeth(s.get('mantle_teeth', 13), 0.55, 5.1))
        if s.get("ribs"):
            self.ribs()
        for side in (1, -1):
            self.arm(side)
        self.head()
        if s.get("soul"):
            c = add(mix(chest, sp[2], 0.42), (0.6, 0, 0))
            wob = lambda x, y, z: (x * (1 + 0.5 * (noise(y * 2 + t * 8, z * 2 + 9) - 0.5)), y * 1.15 + 0.4 * max(0, y) * noise(x * 3 + 5, t * 8), z)
            lit = min(1.0, self.p.get('flare', 1.0))              # it goes out when the unit dies
            self.scene.ball(self.w(c), (self.d((0, 0, 3.6 * lit)), (0, 5.2 * lit, 0), self.d((3.0 * lit, 0, 0))), s["soul"], nu=14, nv=10, shape=wob)
            self.scene.lights.append((self.w(add(c, (3.0, 0, 0))), tuple(v * lit for v in s["soul_tint"]), 15))
            self.scene.lights.append((self.w(add(c, (1.0, 9, 0))), tuple(v * lit for v in s["soul_tint"]), 12))
        if s.get("flame"):
            self.wisp()

    def wisp(self):
        """The wandering light: tongues of cold fire above the open left hand."""
        t, k = self.p.get("t", 0), self.p.get("flare", 1.0)
        c = add(self.palms[-1], (1.0, 3.2, 0))
        for n in range(7):
            q, r0 = n * 2.4, 1.7 if n else 0
            tall = (6.5 + 3.5 * ((n * 0.61 + t * 2) % 1) if n else 13) * k
            fat = (1.7 if n else 3.2) * k
            path, rad = [], []
            for i in range(10):
                v = i / 9
                bend = v * v * 1.8 * math.sin(v * 4 + n + t * math.tau)
                path.append(self.w(add(c, (r0 * math.cos(q) * (1 - 0.5 * v) * k + bend - 1.2 * v * v, tall * v - 1.5, r0 * math.sin(q) * (1 - 0.4 * v) * k + 0.6 * bend))))
                rad.append(fat * math.sin(math.pi * (0.10 + 0.90 * v) ** 0.62) ** 0.9 + 0.05)
            self.scene.tube(path, rad, self.s["flame"], nu=10, uv=[[(n + i / 10, j / 9) for i in range(11)] for j in range(10)])
        self.scene.lights.append((self.w(add(c, (0, 4, 0))), self.s["flame_tint"], 24 * k))

    def strip(self, n, sp, radii, t):
        ph = math.tau * (n * 0.618 + 0.1)
        v0 = 0.42 + 0.16 * ((n * 0.37) % 1)
        long = 0.38 + 0.26 * ((n * 0.71) % 1)
        width = 1.5 + 1.3 * ((n * 0.53) % 1)
        rows = []
        for j in range(11):
            k = j / 10
            v = min(1, v0 + long * k)
            c = spline(sp, v)
            ra, rb = spline(radii, min(v0 + 0.05, 1))
            out = 1.06 + 0.45 * k * k
            swing = 0.28 * k * math.sin(math.tau * (t + 0.35 * k) + n * 1.9)
            q = ph + swing
            fall = -3.5 * k * k
            half = width * (1 - k) ** 0.7 / max(ra, 1) + 0.01
            keep = 1 - 0.55 * k
            rows.append([self.w((c[0] + rb * out * keep * math.cos(q + e * half) - 1.0 * k, self.floor(c[1] + fall) if self.p.get("flat", 1) < 0.9 else c[1] + fall, c[2] + ra * out * keep * math.sin(q + e * half)))
                         for e in (-1, -0.33, 0.33, 1)])
        uv = [[(n * 0.13 + i * 0.02, j / 10) for i in range(4)] for j in range(11)]
        self.scene.add(rows, self.s["body"], uv=uv, closed=False)

    def ribs(self):
        s = self.s
        neck, chest, waist = self.p["spine"][:3]
        for i in range(6):
            v = 0.24 + i * 0.105
            c = spline((neck, chest, waist), v * 1.1)
            ra, rb = 7.0 - 0.5 * abs(i - 2), 5.6 - 0.35 * abs(i - 2)
            path = [self.w((c[0] + rb * math.cos(a), c[1] - 1.8 * math.cos(a), c[2] + ra * math.sin(a))) for a in [math.radians(q) for q in range(-125, 126, 14)]]
            self.scene.tube(path, [0.72] * len(path), s["bone"], nu=6, up=UP)
        path = [self.w(add(spline((neck, chest, waist), 0.2 + 0.13 * i), (5.9 - 0.3 * abs(i - 1), -1.5, 0))) for i in range(5)]
        self.scene.tube(path, [1.1, 1.1, 1.0, 0.8, 0.4], s["bone"], nu=6)

    def arm(self, side):
        s, p, sc = self.s, self.p, self.scene
        big = s.get("hand", 1.0)
        a = p["R" if side > 0 else "L"]
        chest, neck = self.chest, self.neck
        sh = add(mix(neck, chest, 0.42), (a.get("shrug", 0) * 0.3, a.get("shrug", 0), side * s.get("shoulder", 8.2)))
        wrist = add(chest, (a["at"][0], a["at"][1], a["at"][2] * side))
        l1, l2 = s.get("arm", (15.0, 16.0))
        v = sub(wrist, sh)
        far = math.sqrt(dot(v, v))
        if far > (l1 + l2) * 0.985:
            wrist = add(sh, unit(v), (l1 + l2) * 0.985)
            v = sub(wrist, sh)
            far = math.sqrt(dot(v, v))
        hint = a.get("elbow", (-0.6, -0.7, 0.55))
        hint = (hint[0], hint[1], hint[2] * side)
        ax = unit(v)
        h = unit(sub(hint, tuple(dot(hint, ax) * q for q in ax)))
        x = (l1 * l1 - l2 * l2 + far * far) / (2 * far)
        el = add(add(sh, ax, x), h, math.sqrt(max(l1 * l1 - x * x, 0)))
        fore = unit(sub(wrist, el))
        # sleeve
        if s.get("sleeve"):
            reach = s.get("sleeve_to", 0.55)
            path = (add(sh, (0, -0.4, -side * 1.8)), mix(sh, el, 0.5), el, mix(el, wrist, reach))
            wide = s.get("bell", 5.2)
            rad = ((3.4,), (3.6,), (4.0,), (wide,))
            rows, nu, nv = [], 28, 18
            t = p.get("t", 0.0)
            for j in range(nv + 1):
                k = j / nv
                c = spline(path, k)
                d = unit(sub(spline(path, min(k + 0.03, 1)), spline(path, max(k - 0.03, 0))))
                b = cross(d, (0, 0, 1)) if abs(d[2]) < 0.9 else cross(d, (1, 0, 0))
                b = unit(b)
                c2 = cross(d, b)
                r = spline(rad, k)[0]
                row = []
                for i in range(nu):
                    ph = math.tau * i / nu
                    o = add(tuple(q * math.cos(ph) for q in b), c2, math.sin(ph))
                    f = 1 + 0.22 * k * (noise(i / nu * 9, k * 2 + side, 9) - 0.4) * 2
                    q = add(c, (o[0], o[1] * self.p.get("flat", 1.0), o[2]), r * f)
                    low = max(0.0, -o[1])
                    drop = s.get("droop", 9.0) * low * max(0.0, k - 0.35) ** 1.5 * 1.9
                    q = (q[0] - 0.25 * drop + 0.6 * k * math.sin(math.tau * t + i), self.floor(q[1] - drop), q[2])
                    row.append(self.w(q))
                rows.append(row)
            sc.add(rows, s["sleeve"], cut=teeth(9, 0.3, 2.2 + side))
        # bones of the arm
        n = 9
        path = [mix(el, wrist, i / (n - 1)) for i in range(n)]
        r = s.get("wrist", 1.25)
        if not s.get("sleeve"):
            up_ = [mix(sh, el, i / 8) for i in range(9)]
            sc.tube([self.w(q) for q in up_], [r * f for f in (2.1, 2.3, 2.1, 1.8, 1.5, 1.3, 1.25, 1.5, 1.6)], s["skin"], nu=8)
        sc.tube([self.w(q) for q in path], [r * f for f in (1.5, 1.55, 1.5, 1.3, 1.1, 0.95, 0.9, 0.95, 1.25)], s["skin"], nu=8)
        if s.get("iron") and side in s.get("cuffs", (1, -1)):
            self.shackle(wrist, fore, side)
        self.hand(wrist, a.get("dir", fore), a.get("palm", (0, -1, 0)), side, a.get("curl", 25), a.get("spread", 13), big)

    def shackle(self, wrist, fore, side):
        """A broken cuff of the asylum with a few links of its chain."""
        iron, at = self.s["iron"], add(wrist, fore, -2.6)
        self.scene.tube([self.w(add(at, fore, v)) for v in (-1.3, -1.25, -0.5, 0.5, 1.25, 1.3)], [1.6, 2.35, 2.2, 2.2, 2.35, 1.6], iron, nu=12)
        sway = 1.2 * math.sin(math.tau * self.p.get("t", 0) + side)
        c = add(at, (0, -2.4, 0))
        for i in range(self.s.get("links", 4)):
            c = add(c, (sway * 0.22 * i - 0.1, -2.15, 0) if c[1] > 4 else (1.9, 0, 0.7))
            wide = (1, 0, 0.25) if i % 2 else (0.25, 0, 1)
            ring = [self.w(add(add(c, wide, 0.95 * math.cos(q)), (0, 1, 0), 1.55 * math.sin(q))) for q in [i_ * math.tau / 10 for i_ in range(11)]]
            self.scene.tube(ring, [0.42] * 11, iron, nu=5, up=self.d((0.3, 0.1, 1) if i % 2 else (1, 0.1, 0.3)))

    def hand(self, at, d, palm, side, curl, spread, big):
        """d: where the fingers point; palm: which way the palm looks."""
        self.palms = getattr(self, "palms", []) + [add(at, d, 4.0 * big)]
        sc, s = self.scene, self.s
        d = unit((d[0], d[1], d[2]))
        palm = (palm[0], palm[1], palm[2] * side) if len(palm) == 3 else palm
        n = unit(sub(palm, tuple(dot(palm, d) * q for q in d)))
        q = cross(d, n)                                       # across the hand
        back = tuple(-v for v in n)
        # palm
        path = [add(at, d, v * big) for v in (-0.6, 1.0, 2.6, 4.2)]
        self.flat_tube(path, [v * big for v in (1.3, 2.0, 2.5, 2.4)], [v * big for v in (1.1, 1.1, 1.05, 0.9)], q, back, s["skin"])
        thumb = 1 if dot(q, (0, 0, side)) < 0 else -1          # on the inner side
        for i in range(4):
            e = (i - 1.5) / 1.5
            root = add(add(at, d, (4.0 - 0.35 * abs(e)) * big), q, e * 1.9 * big)
            long = (0.92, 1.08, 1.04, 0.84)[i] * s.get("finger", 1.0) * big
            self.finger(root, turn(d, back, -e * spread), n, back, curl * (0.9 + 0.12 * i), long, big)
        root = add(add(at, d, 1.2 * big), q, thumb * 1.8 * big)
        td = unit(add(add(d, q, thumb * 0.9), n, 0.35))
        self.finger(root, td, n, back, curl * 0.6, 0.8 * s.get("finger", 1.0) * big, big)

    def finger(self, root, d, n, back, curl, long, big):
        s, sc = self.s, self.scene
        axis = unit(cross(d, n))
        thick = s.get('thick', 1.22)
        path, rad = [root], [0.95 * thick]
        cur, at = turn(d, axis, -8), root
        claw = s.get("claw", 1.0)
        for length, bend, r in ((3.6, 0.35, 0.72), (0.4, 0, 0.9), (2.8, 1.0, 0.62), (0.4, 0, 0.78)):
            cur = turn(cur, axis, curl * bend)
            at = add(at, cur, length * long)
            path.append(at); rad.append(r * thick)
        sc.tube([self.w(v) for v in path], [r * big for r in rad], s["skin"], nu=7)
        tip, nail, nr = at, [at], [0.72 * thick]
        for k in range(1, 6):
            cur = turn(cur, axis, (curl * 0.8 + 14) / 5)
            tip = add(tip, cur, 0.95 * long * claw)
            nail.append(tip); nr.append(0.72 * thick * (1 - k / 5) ** 0.8 + 0.1)
        sc.tube([self.w(v) for v in nail], [r * big for r in nr], s["nail"], nu=6)

    def flat_tube(self, path, wide, thick, q, back, mat):
        rows = []
        for c, a, b in zip(path, wide, thick):
            rows.append([self.w(add(add(c, q, a * math.cos(i * math.tau / 12)), back, b * math.sin(i * math.tau / 12))) for i in range(12)])
        self.scene.add(rows, mat)

    def axes(self):
        p = self.p
        f = turn((1, 0, 0), (0, 0, 1), p.get("pitch", -8))
        u = turn((0, 1, 0), (0, 0, 1), p.get("pitch", -8))
        y = p.get("look", 0)
        f, u = turn(f, UP, y), turn(u, UP, y)
        roll = p.get("roll", 0)
        u = turn(u, f, roll)
        return cross(f, u), u, f                              # right, up, forward

    def head(self):
        s, p, sc = self.s, self.p, self.scene
        r, u, f = self.axes()
        k = s.get("head", 1.0)
        o = add(add(self.neck, u, 5.6 * k), f, s.get('thrust', 3.4) * k)
        self.o, self.k = o, k
        P = lambda x, y, z: add(add(add(o, r, x * k), u, y * k), f, z * k)     # right, up, forward
        self.P = P
        D = lambda v, m: self.d(tuple(q * m * k for q in v))
        jaw = p.get("jaw", s.get("jaw", 14))
        # neck
        sc.tube([self.w(q) for q in (add(self.neck, (0, -2, 0)), P(0, -3.5, -1.5), P(0, -1, -1))], [2.0 * k, 1.7 * k, 2.0 * k], s["skin"], nu=8)
        skull = s["skull"]
        W, H, L = s.get("face", (3.6, 4.75, 4.7))

        def shape(x, y, z):
            """An ellipsoid pressed into a skull; the result is in units of (W, H, L)."""
            if y < -0.1:                                       # the face narrows to the upper jaw
                q = min(1, (-0.1 - y) / 0.9)
                x *= 1 - 0.30 * q
                if z < 0.1:
                    z *= 1 - 0.5 * q
            if z < 0:
                z *= 1.12
                x *= 1 - 0.10 * max(0, y)
            elif y > 0.25:
                z *= 1 - 0.34 * (y - 0.25)
                y = 0.25 + (y - 0.25) * 0.88
            x -= math.copysign(0.17, x) * math.exp(-((abs(x) - 0.88) / 0.22) ** 2 - ((y - 0.02) / 0.24) ** 2 - ((z - 0.35) / 0.35) ** 2)
            if z > 0:
                # brow, sockets, cheekbones, nose
                for sx in (-1, 1):
                    dd = ((x - sx * 0.42) / 0.28) ** 2 + ((y + 0.06 + 0.35 * (abs(x) - 0.42)) / 0.24) ** 2
                    z -= 0.42 * math.exp(-dd)
                    dd = ((x - sx * 0.66) / 0.22) ** 2 + ((y + 0.38) / 0.13) ** 2
                    z += 0.12 * math.exp(-dd)
                    x += sx * 0.10 * math.exp(-dd)
                    dd = ((x - sx * 0.62) / 0.25) ** 2 + ((y + 0.72) / 0.2) ** 2
                    z -= 0.22 * math.exp(-dd)
                z += 0.10 * math.exp(-((y - 0.30) / 0.12) ** 2) * (abs(x) < 0.85)
                dd = (x / 0.15) ** 2 + ((y + 0.42) / 0.17) ** 2
                z -= 0.24 * math.exp(-dd)
            return x, y, z
        sc.ball(self.w(o), (D(r, W), D(u, H), D(f, L)), skull, nu=40, nv=30, shape=shape)
        # lower jaw, turned about the joint below the ears
        drop = s.get('drop', 0.085) * jaw
        c, si = math.cos(math.radians(jaw)), math.sin(math.radians(jaw))

        def J(x, y, z):                                        # jaw space: joint at (0, -1.6, 0.4)
            return P(x, -1.7 - drop + y * c - z * si, 0.4 + z * c + y * si)
        rows = []
        jl = s.get("chin", 1.0)
        for j in range(9):                                     # from one ear round the chin to the other
            a = math.radians(-100 + 25 * j)
            x, z = 2.5 * math.sin(a) * W / 3.7, 0.2 + 3.5 * jl * max(0, math.cos(a)) ** 0.75
            tall = 2.0 + 0.8 * math.cos(a)
            base = -2.4 - 0.6 * max(0, math.cos(a))
            rows.append([self.w(J(x * (1 + 0.12 * q2), base + tall * 0.5 * q1, z * (1 + 0.10 * q2) + 0.35 * q2)) for q1, q2 in
                         ((1, -0.4), (0.9, 0.6), (0, 1), (-0.8, 0.7), (-1, -0.2), (0, -0.7))])
        sc.add(rows, s["jawbone"], uv=[[(0, 0, 0)] * 7 for _ in rows])
        # the dark throat
        gap = mix(P(0, -3.6, 1.0), J(0, -1.6, 1.0), 0.5)
        sc.ball(self.w(gap), (D(r, 1.9), D(u, 1.0 + jaw * 0.035 + drop * 0.45), D(f, 2.0)), s["dark"], nu=10, nv=6)
        # teeth
        for up in (1, -1):
            n = s.get("teeth", 7)
            for i in range(n):
                a = math.radians(-62 + 124 * i / (n - 1))
                fang = s.get("fang", 0.0) * (1.0 if i in (1, n - 2) else 0.55 if i % 2 else 0.3)
                x, z = 2.35 * math.sin(a) * W / 3.7, 0.5 + 3.35 * math.cos(a)
                if up > 0:
                    a0, a1 = P(x * 0.92, -3.9, z + 0.25), P(x * 0.86, -4.7 - 2.2 * fang, z + 0.1)
                else:
                    a0, a1 = J(x * 0.88, -2.0, z * jl), J(x * 0.85, -1.1 + 1.9 * fang, z * jl + 0.05)
                sc.tube([self.w(a0), self.w(mix(a0, a1, 0.55)), self.w(a1)], [0.52 * k, 0.45 * k, (0.12 if fang else 0.36) * k], s["tooth"], nu=5)
        for sx in (-1, 1):
            e = P(sx * 1.55, -0.1, 2.75 + s.get("eye_out", 0))
            if s.get("eye") and p.get("flare", 1.0) > 0.2:        # they go out when the unit dies
                sc.ball(self.w(e), (D(r, s.get("eye_r", 0.62)), D(u, s.get("eye_r", 0.62) * 0.8), D(f, 0.7)), s["eye"], nu=8, nv=6)
        if s.get("hood"):
            self.hood(P, k)
        if s.get("hair"):
            self.hair(P, k)
        if s.get("horn"):
            self.horns(P, k)
        if s.get("collar"):
            self.collar()

    def hair(self, P, k):
        """Long strands from the back of the skull; `blow` of the pose carries them."""
        s, t = self.s, self.p.get("t", 0)
        blow = self.p["blow"]
        count, fat = s.get("strands", 34), s.get("strand", 0.5)
        for n in range(count):
            a = math.pi * 2 * ((n * 0.618) % 1)
            q = ((n + 0.5) / count) ** 0.5
            # spread over the back of the skull, from the crown to the nape
            x, y = 3.5 * q * math.sin(a), 1.2 + 3.1 * q * math.cos(a)
            z = -0.6 - 4.4 * math.sqrt(max(0, 1.02 - q * q)) + 3.6 * q ** 3 * max(0, math.cos(a))
            at = P(x, y, z)
            long = (11 + 9 * ((n * 0.71) % 1)) * s.get("hair_long", 1.0)
            path, d = [at], unit((-1.0, 0.35 + 0.12 * y, 0.10 * x))
            for i in range(9):
                goal = (blow[0] + 0.3 * math.sin(n * 2.1 + i * 0.8 + t * math.tau), blow[1] + 0.25 * math.sin(n * 0.7 + i + t * math.tau), 0.05 * x + 0.3 * math.sin(n * 1.3 + i * 0.7 + t * math.tau))
                d = unit(mix(d, unit(goal), 0.3))
                at = add(at, d, long / 9)
                at = (at[0], self.floor(at[1]), at[2])
                path.append(at)
            self.scene.tube([self.w(v) for v in path], [fat * k * math.sin(math.pi * min(1, 0.32 + 0.68 * i / 9)) ** 0.8 + 0.07 for i in range(10)], s["hair"], nu=5,
                            uv=[[(n * 0.13 + i * .05, j / 9) for i in range(6)] for j in range(10)])

    def horns(self, P, k):
        """Horns of the skull's own bone, swept back."""
        for sx in (-1, 1):
            path, rad = [], []
            for i in range(12):
                v = i / 11
                path.append(self.w(P(sx * (2.5 + 3.2 * math.sin(v * 1.9)), 2.6 + 6.5 * math.sin(v * 1.5) * self.s.get("horn", 1), -0.2 - 8.5 * v ** 1.2 * self.s.get("horn", 1))))
                rad.append((1.35 * (1 - v) ** 0.75 + 0.06) * k * (1 + 0.10 * math.sin(i * 2.6)))
            self.scene.tube(path, rad, self.s["nail"], nu=8)

    def collar(self):
        """A torn collar that stands up behind the head."""
        s = self.s
        neck, chest = self.neck, self.chest
        tall, cells = s["collar_tall"], 9
        rows, nu, nv = [], 60, 12
        for j in range(nv + 1):
            v = j / nv
            row = []
            for i in range(nu + 1):
                u = i / nu
                a = math.radians(-128 + 256 * u)                # 0 is straight behind
                rx, rz = 8.8 - 2.6 * math.sin(v * math.pi) + 2.4 * v, 5.4 + 1.6 * v
                c = add(mix(chest, neck, 0.55), (0.0, 0, 0))
                lift = (tall * (0.55 + 0.45 * math.cos(a)) + 2.5) * v
                f = 1 + 0.12 * math.sin(u * cells * math.pi * 2) * v
                row.append(self.w((c[0] - rz * f * math.cos(a) - 2.2 * v * v, c[1] - 2.5 + lift, c[2] + rx * f * math.sin(a))))
            rows.append(row)
        self.scene.add(rows, s["collar"], uv=[[(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], closed=False, cut=teeth(cells, 0.55, 6.4))
    def hood(self, P, k):
        s = self.s
        rows, nu, nv = [], 48, 24
        big, peak = s.get("hood_size", 1.0), s.get("peak", 1.2)
        for j in range(nv + 1):
            v = j / nv                                         # 0 at the opening, 1 at the nape
            size = math.sqrt(max(0.0, 1 - (max(0, v - 0.35) / 0.65) ** 2.4))
            row = []
            for i in range(nu):
                a = math.tau * i / nu
                x, y = math.sin(a), math.cos(a)
                f = 1 + 0.16 * min(1, v * 4) * (noise(i / nu * 9, v * 2.4 + 2, 9) - 0.5) * 2
                wide = 5.3 * (1 - 0.10 * max(0, y) ** 2) + 1.6 * max(0, -y) * min(1, v * 2)
                high = 6.3 if y > 0 else 8.4 + 2.2 * v
                z = 2.9 - 10.4 * v + 2.7 * max(0, y) ** 3 * (1 - v) ** 2 - 2.6 * max(0, -y) * (1 - v)
                yy = y * high * big * size * f + 0.4
                b = math.exp(-((v - 0.78) / 0.2) ** 2) * max(0, y) ** 3
                row.append(self.w(P(x * wide * big * size * f, yy + peak * b, z - peak * 1.1 * b)))
            rows.append(row)
        self.scene.add(rows, s["hood"])
        rim = [rows[0][i] for i in range(nu)] + [rows[0][0]]
        self.scene.tube(rim, [0.5 * k * (0.8 + 0.6 * noise(i / 4, 3)) for i in range(len(rim))], s["hood"], nu=6, up=self.d((1, 0.2, 0.1)))


# ----------------------------------------------------------------------------------- the units
def h(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def R(*colours):
    return [h(c) for c in colours]


def skull_of(ramp, **k):
    """Stained bone with the sockets and the nose painted dark."""
    def tex(uv):
        x, y, z = uv
        v = 1 + 0.34 * (noise(x * 6 + 20, y * 6 + 9) - 0.5) + 0.14 * (noise(x * 3 + 50, y * 11 + 9) - 0.5) + 0.18 * (noise(x * 22 + 9, y * 22 + 3) - 0.5)
        v -= 0.35 * max(0, noise(x * 3.1 + 31, y * 3.1 + z * 2 + 11) - 0.55) + 0.30 * max(0, -y - 0.2)
        if z > 0:
            for sx in (-1, 1):
                d = ((x - sx * 0.42) / 0.29) ** 2 + ((y + 0.07 + 0.35 * (abs(x) - 0.42)) / 0.25) ** 2
                v *= 1 - 0.95 * math.exp(-d ** 2)
            d = (x / 0.14) ** 2 + ((y + 0.45) / 0.17) ** 2
            v *= 1 - 0.85 * math.exp(-d ** 2)
        return v
    return Material(ramp, tex, **k)


def burning(uv, face):
    return min(0.99, (0.25 + 0.95 * face ** 1.3) * (1.05 - 0.75 * uv[1]) * (0.8 + 0.4 * noise(uv[0] * 9, uv[1] * 7)))


def glow(*colours):
    return Material(R(*colours), light=True)


def common(bone, robe, trim, eye, weave=0.22, **k):
    """What the three units share. bone, robe, trim: six colours each, from the shadow to the highlight."""
    out = dict(
        wrist=1.45, bell=6.0, strips=7, head=1.28, hand=1.12, finger=1.05, iron=IRON,
        radii=((4.2, 4), (9.4, 6.6), (7.2, 6.0), (9.4, 7.8), (9.8, 8.6), (7.4, 6.8), (2.6, 2.4)),
        body=cloth(robe, weave), sleeve=cloth(robe, weave, 9), mantle=cloth(trim, weave, 4), hood=cloth(trim, weave, 2),
        skin=Material(bone, bone_tex(), ambient=0.3, diffuse=0.95, shine=0.1), nail=Material(bone, ambient=0.32, diffuse=0.95, shine=0.3),
        bone=Material(bone, bone_tex(3)), skull=skull_of(bone, ambient=0.36, diffuse=0.80), jawbone=Material(bone, ambient=0.34, diffuse=0.9),
        tooth=Material(bone, ambient=0.48, diffuse=0.95), dark=Material(R("000000", "0a0606", "140a0a"), ambient=0.2, diffuse=0.4), eye=eye)
    out.update(k)
    return out


IRON = Material(R("050506", "18191c", "3a3c42", "6e727a", "b4bac4", "f0f4f8"), ambient=0.22, diffuse=0.75, shine=0.7, power=10)
OLD_BONE = R("0b0907", "2a241c", "594f40", "8d806a", "b8ad96", "e2dac6")
GREENISH = R("090905", "28261a", "5a5440", "90886a", "bdb698", "e8e2ca")
PALE = R("0b0b0c", "272a2e", "565c60", "8a9292", "b8beba", "e2e4dc")
BLUE, PINK, GREEN = ("1858b0", "48b0ff", "c8f0ff"), ("b02070", "ff60b0", "ffd8f0"), ("109040", "40ff70", "d0ffd8")


def light_in_hand():
    return dict(flame=Material(R("5a0c40", "a01868", "f050a8", "ffa8dc", "fff4fc"), burning, light=True), flame_tint=(130, 36, 84))


def devourer(robe, weave, **k):
    """The body of the Soul Eater: an open chest with the souls it has eaten, horns, fangs and longer claws."""
    return dict(dict(mantle=None, hood=None, ribs=True, horn=1.0, claw=1.7, fang=1, hand=1.2, collar=cloth(robe, weave, 6),
                     radii=((2.2, 2.2), (3.0, 2.4), (3.6, 3.2), (8.8, 7.2), (9.8, 8.6), (7.4, 6.8), (2.6, 2.4)),
                     soul=Material(R("0a5028", "18a050", "50f080", "c0ffc8"), light=True), soul_tint=(20, 190, 80)), **k)


# --- hood: dark cloth, the unit and its upgrade hooded
def hood_base():
    return common(OLD_BONE, R("04060a", "0e1522", "1c2a40", "324a68", "5a789a", "9cb8d0"), R("07090d", "161d26", "2e3a48", "4e5e70", "7e90a2", "bccad6"), glow(*BLUE))


def hood_up():
    return common(OLD_BONE, R("080408", "1e0e1e", "3a1c38", "643458", "9a5c84", "d0a0bc"), R("0b080b", "221a22", "40343e", "685660", "9a8690", "d0c0c8"), glow(*PINK), **light_in_hand())


def hood_alt():
    robe = R("030404", "0a100e", "16211c", "2a3c33", "4c665a", "8ca698")
    return common(GREENISH, robe, robe, glow(*GREEN), **devourer(robe, 0.22, collar_tall=17, hair=cloth(R("030404", "0c100e", "1c2420", "3a4640", "78887e"), 0.35), strands=26, strand=0.8, hair_long=1.25))


# --- shroud: pale cloth, no hood, long dark hair
def shroud(robe, hair, eye, **k):
    robe = R(*robe)
    nail = Material(R("050506", "16181c", "343a42", "666e78", "a0a8b0"), ambient=0.3, diffuse=0.9, shine=0.3)
    out = dict(hood=None, hair=cloth(R(*hair), 0.35), strands=34, strand=0.85, hair_long=1.75, mantle_r=((3.0, 2.6), (7.6, 5.4), (11.6, 7.6), (12.0, 8.6)),
               skin=Material(PALE, bone_tex(), ambient=0.3, diffuse=0.95), nail=nail, skull=skull_of(PALE, ambient=0.36, diffuse=0.74),
               tooth=Material(R("080604", "241d15", "4e412f", "80705a", "b0a084", "dcd0b4"), ambient=0.48, diffuse=0.95))
    return common(PALE, robe, robe, glow(*eye), 0.16, **dict(out, **k))


def shroud_base():
    return shroud(("0c1016", "27303a", "4a5561", "6d7884", "8f9aa3", "b4bcc0"), ("020304", "080b12", "141b28", "2c384c", "5c6c86"), BLUE)


def shroud_up():
    return shroud(("0e090d", "30242e", "574654", "7c6675", "9e8895", "c2b0ba"), ("040204", "10080e", "241420", "44283e", "7a5470"), PINK, **light_in_hand())


def shroud_alt():
    robe = ("080b0a", "1c2925", "354b45", "53705f", "7a9885", "a6bdaa")
    return shroud(robe, ("020302", "080c09", "161e18", "303c32", "66766a"), GREEN, **devourer(R(*robe), 0.16, collar_tall=12, claw=1.8, horn=0.95, strands=28, hair_long=1.4,
                  nail=Material(PALE, ambient=0.32, diffuse=0.9, shine=0.2)))


# --- fire: as "hood", with the hem turning into cold fire
def burning_hem(spec, robe, *fire):
    return dict(spec, body=cloth(R(*robe), spirit=(R(*fire), 0.42, 0.95)))


def fire_base():
    return burning_hem(hood_base(), ("04050a", "10131f", "23293c", "434d66", "74819c", "b4c0d4"), "10246c", "2050c8", "4a96f8", "a8dcff", "f0faff")


def fire_up():
    return burning_hem(hood_up(), ("070407", "191019", "352434", "5c4458", "8e7488", "c8b4c4"), "5a0c40", "a82070", "ec58ac", "ffb0dc", "fff2fa")


def fire_alt():
    return burning_hem(hood_alt(), ("030404", "0a100e", "18221e", "30403a", "5a6e66", "9cb0a6"), "08381c", "148c44", "44dc78", "a8ffbc", "f0fff2")


# ----------------------------------------------------------------------------------- the poses
IDLE = dict(at=(0, 0, 0), yaw=38, pitch=-10, look=-24, roll=0, jaw=22, flare=1.0, blow=(-.75, -.7), flat=1.0,
    spine=((6,71,0),(2,64,0),(-2,50,0),(-2,38,0),(-3,25,0),(-8,11,0),(-17,3,0)),
    R=dict(at=(15,-12,10), dir=(.9,-.25,.35), palm=(-.25,-.75,-.75), curl=20, spread=24, elbow=(-.6,-.7,.55), shrug=0),
    L=dict(at=(17,4,9), dir=(.75,.6,.1), palm=(.7,-.6,-.3), curl=24, spread=24, elbow=(-.6,-.7,.55), shrug=0))


def over(base, **k):
    """base with some values replaced; R and L may be given in part."""
    out = dict(base, **k)
    for side in "RL":
        if side in k:
            out[side] = dict(base[side], **k[side])
    return out


def arm(at, dir, palm, curl=20, spread=24, elbow=(-.6, -.7, .55), shrug=0):
    return dict(at=at, dir=dir, palm=palm, curl=curl, spread=spread, elbow=elbow, shrug=shrug)


def blend(a, b, t):
    if isinstance(a, dict):
        return {k: blend(a[k], b.get(k, a[k]), t) for k in a}
    if isinstance(a, (tuple, list)):
        return tuple(blend(p, q, t) for p, q in zip(a, b))
    return a + (b - a) * t


def timeline(keys, n):
    """keys: [(frame, pose)]; eased between them."""
    out = []
    for i in range(n):
        for (f0, a), (f1, b) in zip(keys, keys[1:]):
            if f0 <= i <= f1:
                t = (i - f0) / (f1 - f0)
                out.append(blend(a, b, t * t * (3 - 2 * t)))
                break
        else:
            out.append(keys[-1][1])
    return out


FLY = over(IDLE, at=(8, 6, 0), yaw=24, pitch=4, look=-24, jaw=26, blow=(-1.2, -.1),
    spine=((17,56,0),(11,52,0),(0,46,0),(-7,41,0),(-16,34,0),(-28,25,0),(-40,19,0)),
    R=arm((19,-6,8), (1,-.1,.1), (-.1,-.9,-.5), 18), L=arm((20,3,7), (1,.15,0), (0,-.9,.4), 18))
ROAR = over(IDLE, yaw=52, pitch=12, look=-14, jaw=40, flare=1.35,
    spine=((3,75,0),(0,67,0),(-1,52,0),(-1,39,0),(-3,25,0),(-8,11,0),(-16,3,0)),
    R=arm((9,9,21), (.35,.85,.45), (.9,-.3,-.2), 26, 26, (-.4,-.9,.5), 2), L=arm((10,10,20), (.35,.85,.45), (.9,-.3,-.2), 26, 26, (-.4,-.9,.5), 2))
GUARD = over(IDLE, yaw=44, pitch=-26, look=-20, jaw=8,
    spine=((8,63,0),(1,58,0),(-5,47,0),(-3,36,0),(-3,24,0),(-8,11,0),(-16,3,0)),
    R=arm((13,8,-3), (.1,.95,-.3), (-1,.1,0), 14, 18, (.2,-.9,.6), 1), L=arm((15,4,-4), (.1,.95,-.3), (-1,.1,0), 14, 18, (.2,-.9,.6), 1))
HURT = over(IDLE, at=(-7, 0, 0), yaw=34, pitch=30, look=-24, jaw=44, blow=(.6, -.6),
    spine=((-9,66,0),(-9,59,0),(-3,48,0),(3,38,0),(7,26,0),(10,13,0),(8,4,0)),
    R=arm((20,3,12), (.8,.5,.3), (0,-.8,-.6), 10, 28), L=arm((19,10,10), (.7,.7,.2), (.3,-.8,-.4), 10, 28))


def loop(pose, n, bob, sway=0.0):
    out = []
    for i in range(n):
        q = math.sin(math.tau * i / n)
        c = math.cos(math.tau * i / n)
        s = [(x, y, z) for x, y, z in pose["spine"]]
        s = tuple((x + sway * k * math.sin(math.tau * i / n - k), y + (bob * q if k < 5 else 0), z + sway * 0.6 * k * c * .3) for k, (x, y, z) in enumerate(s))
        p = over(pose, spine=s, pitch=pose["pitch"] + 1.5 * c, jaw=pose["jaw"] + 4 * q,
                 R=dict(at=mix(pose["R"]["at"], (pose["R"]["at"][0] + 1.2, pose["R"]["at"][1] + 1.6, pose["R"]["at"][2]), c), curl=pose["R"]["curl"] + 6 * q),
                 L=dict(at=mix(pose["L"]["at"], (pose["L"]["at"][0] + .8, pose["L"]["at"][1] - 1.4, pose["L"]["at"][2]), q), curl=pose["L"]["curl"] - 6 * c))
        p["t"] = i / n
        out.append(p)
    return out


def swing(yaw, high, low, rise):
    """A blow with both claws. yaw: where it is aimed; high, low: height of the hand at the hit and after it."""
    back = over(IDLE, at=(-5, 1, 0), yaw=yaw + 10, pitch=8, jaw=40, flare=1.2, blow=(-.6, -.6),
        spine=((-3,74,0),(-4,66,0),(-1,51,0),(2,38,0),(2,25,0),(-2,11,0),(-8,3,0)),
        R=arm((0,18,13), (-.2,1,.1), (1,.1,-.2), 24, 24, (-.8,-.2,.6), 3), L=arm((8,8,12), (.5,.8,.2), (.8,-.5,-.2), 24, 24, (-.5,-.8,.5), 1))
    lunge = rise * .35
    hit = over(IDLE, at=(17, 0, 0), yaw=yaw, pitch=-6 + rise, jaw=46, flare=1.5, blow=(-1.1, .1),
        spine=((14,62 + lunge,0),(8,57 + lunge * .8,0),(-2,46 + lunge * .4,0),(-9,36,0),(-17,25,0),(-28,13,0),(-39,6,0)),
        R=arm((24,high,2), (1,high * .035,-.15), (.1,-.8,-.7), 16, 28, (-.4,.3,.8), 2), L=arm((14,high - 8,10), (.8,0,.1), (.2,-.9,-.3), 30, 24))
    after = over(hit, at=(16, 0, 0), jaw=30, pitch=-14 + rise * .6,
        R=arm((17,low,-7), (.5,-.8 + rise * .02,-.5), (-.6,-.4,-.6), 34, 22, (-.1,.2,1), 0), L=arm((20,high - 2,5), (1,.2,-.2), (.1,-.9,-.3), 18, 28))
    start = over(IDLE)
    ps = timeline([(0, blend(start, back, .45)), (2, back), (4, hit), (5, after), (8, start)], 8)
    for i, p in enumerate(ps):
        p["t"] = (i / 8) % 1
    return ps


def dying(n=9):
    kneel = over(HURT, at=(-9, 0, 0), pitch=24, jaw=46,
        spine=((-12,46,0),(-11,39,0),(-6,29,0),(0,20,0),(6,12,0),(12,6,0),(16,3,0)),
        R=arm((8,18,13), (.2,1,.3), (.9,0,-.2), 18, 28, (.2,-.9,.6)), L=arm((9,20,11), (.2,1,.2), (.9,0,-.2), 18, 28, (.2,-.9,.6)))
    fall = over(kneel, flare=.6, at=(-8, 0, -5), pitch=44, jaw=40, roll=14, flat=.75,
        spine=((-19,24,0),(-14,19,0),(-6,13,0),(1,9,0),(8,6,0),(16,4,0),(23,2,0)),
        R=arm((6,11,14), (.3,.6,.7), (.5,.5,-.3), 30, 24, (.1,-.5,.8)), L=arm((8,12,9), (.4,.8,.2), (.8,.3,-.2), 30, 24, (.1,-.5,.8)))
    down = over(fall, at=(-6, 0, -9), pitch=62, jaw=30, roll=26, flat=.42, flare=.05,
        spine=((-20,7,0),(-14,6,0),(-6,5,0),(1,4,0),(9,3.5,0),(18,2.5,0),(26,1.5,0)),
        R=arm((7,-3,15), (.5,-.12,.8), (0,-1,0), 34, 22, (0,.1,1)), L=arm((9,-2,10), (.8,-.1,.4), (0,-1,0), 34, 22, (0,.1,1)))
    ps = timeline([(0, blend(IDLE, HURT, .5)), (1, HURT), (3, kneel), (5, fall), (7, down), (8, down)], n)
    for i, p in enumerate(ps):
        p["t"] = min(i, 7) / 8
    return ps


def turning(n=4):
    front = over(IDLE, yaw=90, look=0, R=arm((14,-12,12), (.8,-.4,.2), (-.3,-.9,-.2), 20, 22), L=arm((14,-8,12), (.8,-.2,.2), (-.3,-.9,-.2), 20, 22))
    return [dict(blend(IDLE, front, i / (n - 1)), t=0.0) for i in range(n)]


def groups():
    def single(keys, n, t0=0.0):
        ps = timeline(keys, n)
        for i, p in enumerate(ps):
            p["t"] = (t0 + i / n) % 1
        return ps
    turn_ = turning()
    return {
        0: loop(FLY, 8, 1.6, .5),
        1: single([(0, blend(IDLE, ROAR, .12)), (3, ROAR), (6, ROAR), (10, IDLE)], 10),
        2: loop(IDLE, 8, 1.2, .25),
        3: single([(0, blend(IDLE, HURT, .55)), (1, HURT), (2, HURT), (6, IDLE)], 6),
        4: single([(0, blend(IDLE, GUARD, .5)), (2, GUARD), (5, GUARD), (8, IDLE)], 8),
        5: dying(),
        7: turn_, 8: turn_[::-1], 9: turn_, 10: turn_[::-1],
        11: swing(-28, 14, -2, 22), 12: swing(26, 2, -14, 0), 13: swing(58, -8, -20, -16),
    }

# ----------------------------------------------------------------------------------- the files
UNITS = {"apparition": "base", "willOWisp": "up", "soulEater": "alt"}   # name of the pictures -> which of the three
STYLE = "shroud"                         # "hood", "shroud" or "fire"

WIDTH, HEIGHT, GROUND, SIZE = 450, 400, (196, 265), 1.13                 # the canvas of every creature of the game
PORTRAIT = over(IDLE, yaw=50, pitch=-3, look=-22, jaw=34, flare=1.05,
    R=arm((13,-15,13), (.75,.45,.3), (.6,-.5,-.6), 24, 26, (-.5,-.8,.6)), L=arm((13,3,9), (.35,.9,.15), (.8,-.4,-.3), 24, 28, (-.4,-.9,.5), 1))


def held_out(pose, group):
    """The pose of a unit with a flame in the left hand: in these groups the hand came up before the face and the flame hid it."""
    if group == 4:
        return over(pose, L=dict(IDLE["L"], at=(21, 3, 9)))
    if group == 11:
        x, y, z = pose["L"]["at"]
        return over(pose, L=dict(at=(max(x, 23), min(y, 3), z), dir=(.9, .4, .1), palm=(.5, -.8, -.3)))
    return pose


def spec_of(name, style):
    return globals()[f"{style}_{UNITS[name]}"]()


def shadow(figure, w, h, ox, oy, k, view):
    _, hit = raster(w, h, ox, oy, k, [g for g in figure.scene.grids if not g.mat.light], view, False)
    return {(i % w, i // w) for i in range(w * h) if hit[i]}


def on_field(p):
    """Where a point throws its shadow in a battle: to the right and a little up, as the game's own units."""
    return p[0] + 0.13 * p[1], p[2] * ST * 0.8 - 0.25 * p[1], 0


def on_map(p):
    return p[0] - 0.60 * p[1], p[2] * ST - 0.46 * p[1], 0


def whole(px, dx=0, dy=0):
    return {(x + dx, y + dy): tuple(int(v) for v in c) for (x, y), c in px.items()}


def battle_frame(job):
    name, style, group, number = job
    s, pose = spec_of(name, style), groups()[group][number]
    f = Fig(s, held_out(pose, group) if s.get("flame") else pose)
    w, h, ox, oy = 230, 170, 104, 132
    dx, dy = GROUND[0] - ox, GROUND[1] - oy
    return whole(render(f.scene, w, h, ox, oy, SIZE), dx, dy), {(x + dx, y + dy) for x, y in shadow(f, w, h, ox, oy, SIZE, on_field)}


def map_frame(job):
    name, style, number = job
    s = spec_of(name, style)
    s.update(head=s["head"] * 1.12, hand=s["hand"] * 1.15)               # still seen at half the size
    f = Fig(s, loop(over(IDLE, yaw=48), 8, 1.6, 0.3)[number])
    return whole(render(f.scene, 64, 64, 47, 60, 0.58)), shadow(f, 64, 64, 47, 60, 0.58, on_map)


def palette(frames, slots=246):
    """-> 256 colours, the first eight with the game's own meaning, and the index of every colour used."""
    use = Counter()
    for px, _ in frames:
        use.update(px.values())
    strip = Image.new("RGB", (sum(use.values()), 1))
    strip.putdata([c for c, n in use.items() for _ in range(n)])
    flat = strip.quantize(slots, Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).getpalette()[:3 * slots]
    fresh = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    row, chart = Image.new("RGB", (len(use), 1)), Image.new("P", (1, 1))
    row.putdata(list(use))
    chart.putpalette([v for c in (fresh + [fresh[0]] * 256)[:256] for v in c])
    index = {c: i + 8 if i < len(fresh) else 8 for c, i in zip(use, row.quantize(palette=chart, dither=Image.Dither.NONE).getdata())}
    own = [(0, 255, 255), (255, 150, 255), (255, 100, 255), (255, 50, 255), (255, 0, 255), (255, 255, 0), (180, 0, 255), (0, 255, 0)]
    return (own + fresh + [(0, 0, 0)] * 256)[:256], index


def indices(px, dark, index, w, h, outline):
    """A frame in palette indices: 4 and 1 are the shadow and its edge, 5 to 7 the outline of the selected unit."""
    out = bytearray(w * h)
    for x, y in dark:
        if 0 <= x < w and 0 <= y < h:
            out[y * w + x] = 4 if all(p in dark for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))) else 1
    if outline:
        for p in {(x + i, y + j) for x, y in px for i in (-1, 0, 1) for j in (-1, 0, 1)} - set(px):
            if 0 <= p[0] < w and 0 <= p[1] < h:
                at = p[1] * w + p[0]
                out[at] = {0: 5, 4: 6, 1: 7}[out[at]]
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            out[y * w + x] = index[c]
    return out


def battle(name, style, run):
    poses = groups()
    keys = [(g, i) for g in poses for i in range(len(poses[g]))]
    drawn = list(run(battle_frame, [(name, style, *k) for k in keys]))
    colours, index = palette(drawn)
    frames = {k: (WIDTH, HEIGHT, indices(*d, index, WIDTH, HEIGHT, True)) for k, d in zip(keys, drawn)}
    return defio.write_def(dict(type=66, w=WIDTH, h=HEIGHT, palette=colours, frames=frames,
                                groups=[(g, [(f"SE{g:02}_{i:02}.pcx", (g, i)) for i in range(len(poses[g]))]) for g in poses]))


def adventure(name, style, run):
    drawn = list(run(map_frame, [(name, style, i) for i in range(8)]))
    colours, index = palette(drawn)
    return defio.write_def(dict(type=67, w=64, h=64, palette=colours, groups=[(0, [(f"SEM{i:02}.pcx", i % 8) for i in range(24)])],
                                frames={i: (64, 64, indices(*d, index, 64, 64, False)) for i, d in enumerate(drawn)}))


def portrait(name, style, scenery, w=58, h=64, k=1.72, at=(27, 20)):
    """scenery: the background of the town's portraits, or None for the small icon, which has none."""
    s = spec_of(name, style)
    s["eye_r"] = 0.38
    f = Fig(s, PORTRAIT)
    x, y, _ = project(f.w(f.o))
    px = render(f.scene, w, h, at[0] - x * k, at[1] + (5 if s.get("horn") else 0) - y * k, k)
    im = scenery.convert("RGBA") if scenery else Image.new("RGBA", (w, h))
    if scenery:                          # darker right behind the unit, as in the town's other portraits
        mask = Image.new("L", (w, h))
        for p in px:
            mask.putpixel(p, 255)
        mask = mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.6))
        im = Image.composite(Image.new("RGBA", (w, h), (4, 3, 8, 255)), im, mask)
    for (x, y), c in px.items():
        fade = 1 - 0.45 * max(0, (y / h - 0.55) / 0.45) if scenery else 1
        im.putpixel((x, y), (*(int(v * fade) for v in c), 255))
    return im


def picture(name, key, scenery=None, style=None):
    """The file of one picture of a unit. name: one of UNITS; key: "animation", "map", "iconLarge" or "iconSmall" as in the
    creature's "graphics"; scenery: the background of the town's portraits, needed for "iconLarge"."""
    style = style or STYLE
    if key in ("animation", "map"):
        with multiprocessing.Pool(4) as pool:
            return (battle if key == "animation" else adventure)(name, style, pool.map)
    im = portrait(name, style, scenery) if key == "iconLarge" else portrait(name, style, None, 32, 32, 1.02, (14, 11))
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()
