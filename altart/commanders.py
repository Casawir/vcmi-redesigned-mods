"""Looks of the commanders that shared a model with a unit, were put together from parts of units or did not fit their town.

Each one is a whole figure that its author drew and animated and that no unit of the installed game uses:

- tracker (Ruins): the masked Veteran Tracker the Ruins mod made for its commanders, kept in its submod "legacy", which
  is switched off. It had no figure on the adventure map.
- confessor (Cathedral): the elder with the raven from the mod Kremlin Expansion, his red cloth turned crimson. He
  defends with his staff instead of a growing tree.
- drummer (Bulwark): the shaman with the drum from the mod Ark, an eighth larger, in the blue and white of the Bulwark.
  He shoots with the movement of his spell.
- from Kremlin Expansion: paladin (Castle), the Volot, smaller, for he stands on one hex; leshy (Rampart), whose missile
  is the Druids'; wolverine (Stronghold), the shaman in the skin of a wolverine; alconost (Conflux), who folds his wings
  to defend and falls over without the flash of light; smith (Highlands), an eighth larger.
- from Nevermore: sorceress (Dungeon), the Empath, without her balls, rune circle, scattered dots and burst of light.
- from Cradle: lady (Necropolis), a tenth larger.
- from submods of the installed game that are switched off: asmodeus (Inferno) and queen (Tower), the Yuki-onna, from the
  Sanctuary of Tears of Ashan; mole (Preserve), the High Druid of its "classic" look, without the ball of his spell.
- demon (Asylum): the town's own Demon of Dream in the dark violet of its army.

The drummer, alconost, smith, confessor and sorceress fall over and lie on the ground when they die: their own frames,
turned, stand in for a flattened figure or one that sinks into the ground.

build() returns the files, CONFIG has what goes to townCommanders.json. The town mods are read from the installed game.
The archives of the other mods have to lie in the folder of the sources, under the names in ARCHIVES.
"""
import colorsys
import functools
import io
import math
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import defio, engine, lod, portraits4
from .engine import luma
from .units import ramp

# the commits the figures were cut from: a later state of a mod may name or draw its files differently
COMMITS = {"ark-town": "0709148a11bd578c45658e862890fbba1d73cc58",
           "cradle-town": "31038efcd430ea71060f5000fbb0ddb2ea012f61",
           "kremlin-town": "4b9419ee7621b99a02cb883df47ef4c90cba2d82",
           "nevermore-town": "138c508e60a2a0024f80da4dc92bec15c7aaa3cf"}
ARCHIVES = {name: f"https://github.com/vcmi-mods/{name}/archive/{commit}.zip" for name, commit in COMMITS.items()}
FOLDER = "balans/commanders/"
# the installed mods the commanders are made from
MODS = ("tears-of-ashan.toa-cathedral-town", "tears-of-ashan.toa-sanctuary-town", "tears-of-ashan.toa-ashan-sounds",
        "hota.bulwark", "ruins-town", "ruins-town.04modern.legacy", "highlands-town.04modern",
        "preserve-town", "preserve-town.classic", "asylum-town")
PAINTED = Path(__file__).parent / "painted"
KEYS = ((0, 255, 255), (255, 150, 255), (255, 100, 255), (255, 50, 255), (255, 0, 255), (255, 255, 0), (180, 0, 255), (0, 255, 0))
EDGE, SHADE, RING = 1, 4, {0: 5, 4: 6, 1: 7}     # border and inside of a shadow; the selection outline over each ground


@functools.lru_cache(maxsize=None)
def names(archive):
    with zipfile.ZipFile(archive) as z:
        return {n.lower(): n for n in z.namelist()}


def read(archive, ending):
    """The file of the archive whose path ends so."""
    if not Path(archive).is_file():
        url = ARCHIVES.get(Path(archive).stem)
        sys.exit(f"{archive} not found" + (f": download it from {url}" if url else ""))
    found = [n for low, n in names(archive).items() if low.endswith(ending.lower())]
    if len(found) != 1:
        sys.exit(f"{archive}: {len(found)} files end with {ending}, expected one")
    with zipfile.ZipFile(archive) as z:
        return z.read(found[0])


def picture(data):
    """An icon; the game reads cyan as transparent."""
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    image.putdata([(0, 0, 0, 0) if p[:3] == KEYS[0] else p for p in image.getdata()])
    return image


def look(name, climax, upper, middle, lower, shot, angles, on_map=True):
    """The "graphics" of a commander. climax: the missile flies while the frame before this one is shown. upper, middle,
    lower: where it leaves the figure. on_map: the commander has a figure for the adventure map."""
    offset = {f"{side}{axis}": v for side, at in (("upper", upper), ("middle", middle), ("lower", lower)) for axis, v in zip("XY", at)}
    return {"animation": f"{FOLDER}{name}.def", **({"map": f"{FOLDER}{name}Map.def"} if on_map else {}),
            "iconSmall": f"{FOLDER}{name}Small.png", "iconLarge": f"{FOLDER}{name}Large.png",
            "missile": {"projectile": shot, "attackClimaxFrame": climax, "offset": offset, "frameAngles": angles}}


def named(singular, plural):
    return {"singular": singular, "plural": plural}


def heard(attack, defend, killed, move, wince, shoot):
    return dict(attack=attack, defend=defend, killed=killed, move=move, wince=wince, shoot=shoot)


NINE = [90, 72, 45, 27, 0, -27, -45, -72, -90]
TWELVE = NINE + [0, 0, 0]
TRACKER = dict(graphics=look("tracker", 8, (39, -51), (28, -52), (2, -50), f"{FOLDER}trackerShot.def", [-90, -45, 0, 45, 90]),
               sound={"shoot": "HALFATTK.wav"})
# what townCommanders.json has to say about each commander, on top of what is there
CONFIG = {
    "ruins-town.04modern:rn_creature_cm3": TRACKER,
    "ruins-town.04modern:rn_creature_cm3_up": TRACKER,
    "cathedralCommander": dict(
        graphics={**look("confessor", 4, (34, -76), (36, -59), (24, -40), f"{FOLDER}confessorShot.def", TWELVE),
                  "timeBetweenFidgets": 1, "animationTime": {"walk": 1.0, "idle": 10.0, "attack": 1.0}},
        sound={"attack": "AMAGATTK.wav", "defend": "AMAGDFND.wav", "killed": "AMAGKILL.wav", "move": "AMAGMOVE.wav",
               "shoot": f"{FOLDER}confessorShot.wav", "wince": "AMAGWNCE.wav"}),
    "hota.bulwark:grandshaman": dict(graphics={
        **look("drummer", 8, (28, -43), (28, -43), (28, -43), "hota/bulwark/creatures/battle/projectile/PSHAM.def", NINE),
        "mapAttackFromRight": f"{FOLDER}drummerRight.png", "mapAttackFromLeft": f"{FOLDER}drummerLeft.png"}),
    "wog-commanders:paladin1": dict(
        graphics=look("paladin", 4, (44, -88), (52, -70), (48, -40), "CPRZEAX.def", TWELVE, on_map=False)),
    "wog-commanders:hierophant1": dict(
        name=named("Leshy", "Leshies"),
        graphics=look("leshy", 7, (28, -62), (32, -52), (30, -36), "PMAGEX.def", NINE, on_map=False),
        sound=heard("LICHATTK.wav", "TREEDFND.wav", "PSYCKILL.wav", "MAGEMOVE.wav", "MAGEWNCE.wav", "MAGESHOT.wav")),
    "wog-commanders:templeGuardian1": dict(
        name=named("Snow Queen", "Snow Queens"),
        graphics=look("queen", 6, (30, -84), (36, -76), (30, -64), "PICEE.def", NINE, on_map=False),
        sound=heard(*(f"{FOLDER}queen{n}.mp3" for n in ("Attack", "Defend", "Killed", "Move", "Wince", "Shoot")))),
    "wog-commanders:succubus1": dict(
        name=named("Asmodeus", "Asmodeus"),
        graphics=look("asmodeus", 5, (40, -60), (46, -36), (40, -20), "CPRGOGX.def", TWELVE, on_map=False),
        sound=heard(*(f"{FOLDER}asmodeus{n}.mp3" for n in ("Attack", "Wince", "Killed", "Move", "Wince")), "MGOGSHOT.wav")),
    "wog-commanders:soulEater1": dict(
        name=named("White Lady", "White Ladies"),
        graphics={**look("lady", 6, (52, -72), (56, -60), (36, -36), f"{FOLDER}ladyShot.def", [0] * 8, on_map=False),
                  "animationTime": {"attack": 1}},
        sound=heard(f"{FOLDER}ladyAttack.wav", "MONKDFND.wav", f"{FOLDER}ladyKilled.wav", "MONKMOVE.wav",
                    f"{FOLDER}ladyWince.wav", "LICHSHOT.wav")),
    "wog-commanders:brute1": dict(
        name=named("Dark Sorceress", "Dark Sorceresses"),
        graphics=look("sorceress", 6, (40, -72), (40, -62), (40, -44), f"{FOLDER}sorceressShot.def", NINE, on_map=False),
        sound=heard(f"{FOLDER}sorceressAttack.wav", f"{FOLDER}sorceressDefend.wav", "PHOEKILL.wav",
                    f"{FOLDER}sorceressMove.wav", f"{FOLDER}sorceressWince.wav", f"{FOLDER}sorceressShoot.wav")),
    "wog-commanders:ogreLeader1": dict(
        name=named("Wolverine Shaman", "Wolverine Shamans"),
        graphics=look("wolverine", 5, (28, -90), (28, -88), (28, -84), "CPRGTIX.def", TWELVE, on_map=False),
        sound=heard("MUMYATTK.wav", "AMAGDFND.wav", "GNOLKILL.wav", "WELFMOVE.wav", "GNOLWNCE.wav", "OGRMSHOT.wav")),
    "wog-commanders:astralSpirit1": dict(
        name=named("Alconost", "Alconosts"),
        graphics=look("alconost", 5, (26, -90), (30, -84), (26, -72), "CPRZEAX.def", TWELVE, on_map=False),
        sound=heard(f"{FOLDER}alconostAttack.wav", f"{FOLDER}alconostDefend.wav", f"{FOLDER}alconostKilled.wav",
                    "ANGLMOVE.wav", f"{FOLDER}alconostWince.wav", f"{FOLDER}alconostAttack.wav")),
    "highlands-town.04modern:bcommander": dict(
        name=named("Runesmith", "Runesmiths"),
        graphics=look("smith", 7, (12, -108), (12, -108), (12, -108), f"{FOLDER}smithShot.def", TWELVE),
        sound=heard("SWRDATTK.wav", "ORCCDFND.wav", "SWRDKILL.wav", "SWRDMOVE.wav", "SWRDWNCE.wav", "ORCCSHOT.wav")),
    "preserve-town.modern:fcommander": dict(
        name=named("Mole Druid", "Mole Druids"),
        graphics=look("mole", 6, (38, -89), (36, -89), (24, -89), "PMAGEX.def", NINE, on_map=False),
        sound=heard(*(f"{FOLDER}mole{n}.wav" for n in ("Attack", "Defend", "Killed", "Move", "Wince", "Shoot")))),
    "asylum-town:acommander": dict(
        graphics={"animation": f"{FOLDER}demon.def", "iconSmall": f"{FOLDER}demonSmall.png", "iconLarge": f"{FOLDER}demonLarge.png"}),
}


# ---- frames: a figure and its shadow as pictures, so that they can be coloured and scaled

class Pose:
    """One frame: `figure` is RGBA, `shadow` L with 255 inside, 128 on the border. Both cover the part of the canvas that
    starts at `at`. `ringed`: the frame carries the selection outline."""

    def __init__(self, figure, shadow, at, ringed):
        self.figure, self.shadow, self.at, self.ringed = figure, shadow, at, ringed


def poses(sprite):
    """{offset: Pose} of a DEF."""
    out = {}
    solid = [(*c, 255) for c in sprite["palette"]]
    figure = [(0, 0, 0, 0) if i in engine.EMPTY else c for i, c in enumerate(solid)]
    shadow = [255 if i in (4, 6) else 128 if i in (1, 7) else 0 for i in range(256)]
    for off, (w, h, px) in sprite["frames"].items():
        whole = Image.frombytes("L", (w, h), bytes(px))
        x0, y0, x1, y1 = whole.getbbox() or (0, 0, 1, 1)
        box = (max(0, x0 - 2), max(0, y0 - 2), min(w, x1 + 2), min(h, y1 + 2))
        part = whole.crop(box)
        body = Image.new("RGBA", part.size)
        body.putdata([figure[i] for i in part.getdata()])
        out[off] = Pose(body, part.point(shadow), box[:2], engine.OUTLINE in px)
    return out


def coloured(image, colour):
    memo = {}
    def new(p):
        if p[3] and p[:3] not in memo:
            memo[p[:3]] = tuple(max(0, min(255, round(v))) for v in colour(p[:3]))
        return (*memo[p[:3]], p[3]) if p[3] else p
    image = image.copy()
    image.putdata([new(p) for p in image.getdata()])
    return image


def scaled(pose, times, pivot, to=None):
    """The pose `times` as large; `pivot`, a point of the canvas, lands on `to`."""
    to = to or pivot
    w, h = (max(1, round(v * times)) for v in pose.figure.size)
    exact = [to[n] + (pose.at[n] - pivot[n]) * times for n in (0, 1)]
    at = round(exact[0]), round(exact[1])
    # sample so that the rounding of the corner does not shake the figure from frame to frame
    box = [(at[n] - exact[n]) / times for n in (0, 1)]
    box += [box[0] + w / times, box[1] + h / times]
    pad = math.ceil(1 / times) + 2
    def resize(image, how):
        big = Image.new(image.mode, (image.width + 2 * pad, image.height + 2 * pad))
        big.paste(image, (pad, pad))
        return big.resize((w, h), how, tuple(v + pad for v in box))
    figure = resize(pose.figure.convert("RGBa"), Image.Resampling.LANCZOS if times > 1 else Image.Resampling.HAMMING).convert("RGBA")
    alpha = figure.getchannel("A").point(lambda v: 255 if v > 118 else 0)
    figure = figure.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, 30, 0)).convert("RGBA")
    figure.putalpha(alpha)
    shadow = resize(pose.shadow, Image.Resampling.BILINEAR if times > 1 else Image.Resampling.HAMMING)
    return Pose(figure, shadow.point(lambda v: 255 if v > 190 else 128 if v > 70 else 0), at, pose.ringed)


def mirrored(pose, width):
    figure, shadow = (i.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for i in (pose.figure, pose.shadow))
    return Pose(figure, shadow, (width - pose.at[0] - figure.width, pose.at[1]), pose.ringed)


def indexed(frames, size):
    """{key: Pose} -> palette and {key: canvas of palette indices}, all in one palette."""
    colours = [p[:3] for pose in frames.values() for p in pose.figure.getdata() if p[3]]
    strip = Image.new("RGB", (len(colours), 1))
    strip.putdata(colours)
    strip = strip.quantize(248, Image.Quantize.MEDIANCUT, kmeans=1, dither=Image.Dither.NONE)
    values, taken = strip.getpalette()[:3 * 248], iter(strip.getdata())
    palette = list(KEYS) + [tuple(values[i:i + 3]) for i in range(0, len(values), 3)]
    palette += [(0, 0, 0)] * (256 - len(palette))
    w, h = size
    canvases = {}
    for key, pose in frames.items():
        px = bytearray(w * h)
        bodies = set()
        shadow = pose.shadow.tobytes()
        for n, p in enumerate(pose.figure.getdata()):
            x, y = pose.at[0] + n % pose.figure.width, pose.at[1] + n // pose.figure.width
            value = next(taken) + 8 if p[3] else {255: SHADE, 128: EDGE}.get(shadow[n], 0)
            if 0 <= x < w and 0 <= y < h and value:
                px[y * w + x] = value
                if p[3]:
                    bodies.add((x, y))
        if pose.ringed:
            for x, y in {(x + i, y + j) for x, y in bodies for i in (-1, 0, 1) for j in (-1, 0, 1)} - bodies:
                if 0 <= x < w and 0 <= y < h:
                    px[y * w + x] = RING[px[y * w + x]]
        canvases[key] = px
    return palette, canvases


def battle(sprite, change=lambda pose: pose):
    palette, canvases = indexed({off: change(pose) for off, pose in poses(sprite).items()}, (sprite["w"], sprite["h"]))
    frames = {off: (sprite["w"], sprite["h"], px) for off, px in canvases.items()}
    return dict(sprite, palette=palette, frames=frames)


# ---- the adventure map

def map_figure(sprite, groups, height, size, ground):
    """The figure on the adventure map: the battle frames of `groups` one after another, made `height` pixels tall. It looks
    to the left, because there the shadow of the map falls."""
    table, drawn = dict(sprite["groups"]), poses(sprite)
    order = [off for group in groups for _, off in table[group]]
    times, pivot = measure(drawn[table[2][0][1]], sprite["w"], height)
    small = {}
    for off in dict.fromkeys(order):
        small[off] = cast(scaled(mirrored(drawn[off], sprite["w"]), times, pivot, ground), ground[1])
    palette, canvases = indexed(small, size)
    items = [(f"f{n:03}.pcx", off) for n, off in enumerate(order)]
    return defio.write_def(dict(type=0x43, w=size[0], h=size[1], palette=palette, groups=[(0, items)],
                                frames={off: (*size, px) for off, px in canvases.items()}))


def cast(pose, ground):
    """The shadow of the adventure map: the figure laid down to the upper left, as on the figures of the game."""
    w, h = pose.figure.size
    foot = ground - pose.at[1]
    reach, rise = 0.52, 0.62       # to the left and up for every pixel of height, measured on the Trackers of the Ruins
    wide = w + round(h * reach) + 4
    flat = pose.figure.getchannel("A").transform(
        (wide, h), Image.Transform.AFFINE, (1, -reach / rise, w - wide + foot * reach / rise, 0, 1 / rise, foot - foot / rise),
        Image.Resampling.BILINEAR)
    inside = flat.point(lambda v: 255 if v > 127 else 0)
    border = ImageChops.subtract(inside, inside.filter(ImageFilter.MinFilter(3)))
    shadow = Image.composite(Image.new("L", flat.size, 128), inside, border)
    figure = Image.new("RGBA", flat.size)
    figure.paste(pose.figure, (wide - w, 0))
    return Pose(figure, shadow, (pose.at[0] + w - wide, pose.at[1]), False)


def measure(standing, width, height):
    """How many times smaller the figure gets, and the ground under its middle after mirroring."""
    x0, y0, x1, y1 = mirrored(standing, width).figure.getbbox()
    left, top = mirrored(standing, width).at
    return height / (y1 - y0), (left + (x0 + x1) / 2, top + y1)


def strike(sprite, group, number, height, size, ground, right):
    """The picture of a fight on the adventure map; `right`: the enemy stands on the right."""
    drawn, table = poses(sprite), dict(sprite["groups"])
    times, pivot = measure(drawn[table[2][0][1]], sprite["w"], height)
    pose = drawn[table[group][number][1]]
    if right:
        pivot = sprite["w"] - pivot[0], pivot[1]
    else:
        pose = mirrored(pose, sprite["w"])
    palette, canvases = indexed({0: cast(scaled(pose, times, pivot, ground), ground[1])}, size)
    image = Image.frombytes("P", size, bytes(canvases[0]))
    image.putpalette([v for c in palette for v in c])
    return saved(image)


def saved(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


# ---- portraits

def cut(portrait, blank, colour=None, limit=12):
    """The figure of a portrait, found by the difference to its blank scenery."""
    figure = colour(portrait) if colour else portrait.copy()
    figure.putalpha(portraits4.cut_out(portrait, blank.convert("RGB"), limit))
    return figure


def framed(figure, scenery=None, box=None, size=None, sharp=60):
    """The part `box` of a figure in front of the scenery of its new town."""
    if box:
        figure = figure.convert("RGBa").resize(size or figure.size, Image.Resampling.LANCZOS, box).convert("RGBA")
        alpha = figure.getchannel("A")
        figure = figure.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, sharp, 0)).convert("RGBA")
        figure.putalpha(alpha if scenery else alpha.point(lambda v: 255 if v > 118 else 0))
    if not scenery:
        return figure
    scenery = scenery.convert("RGBA")
    scenery.alpha_composite(figure)
    return scenery.convert("RGB")


# ---- colours

CRIMSON = ramp((20, 2, 6), (96, 10, 18), (158, 24, 32), (206, 84, 72))
TEAL = ramp((8, 12, 16), (20, 36, 46), (38, 70, 84), (78, 118, 130), (150, 180, 184))
FROST = ramp((18, 26, 48), (58, 76, 116), (116, 142, 184), (176, 198, 222), (236, 242, 248))
VIOLET = ramp((6, 4, 14), (30, 20, 50), (66, 44, 92), (122, 92, 144), (206, 186, 206))
SNOW = ramp((16, 18, 22), (88, 92, 98), (172, 176, 180), (236, 238, 238))


def vestments(c):
    r, g, b = c
    red = r > 1.7 * g and b > 0.8 * g and r > 52        # skin and wood have less blue than green
    return CRIMSON(min(1, luma(c) / 150)) if red else c


def northern(c):
    """The brown coat becomes teal, the grey fur white. The face stays."""
    h, s, _ = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    if 0.36 < h < 0.72 and s > 0.1:
        return c
    return SNOW(min(1, luma(c) / 190)) if s < 0.17 else TEAL(min(1, luma(c) / 170))


def star(c):
    """The colour of the star painted on the drum."""
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    return 0.12 < h < 0.24 and s > 0.14 and v > 0.24


def drum(image):
    """Which pixels belong to the drum: an ellipse fitted to its star, and the bright rim on the side away from the coat."""
    px, (w, h) = image.load(), image.size
    points = [(x, y) for y in range(h) for x in range(w) if px[x, y][3] and star(px[x, y][:3])]
    if len(points) < 12:
        return set()
    near = lambda p, q: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < 60
    middle = max(points, key=lambda p: sum(near(p, q) for q in points))
    inner = [q for q in points if (middle[0] - q[0]) ** 2 + (middle[1] - q[1]) ** 2 < 170]
    for _ in range(6):
        n = len(inner)
        mx, my = (sum(p[i] for p in inner) / n for i in (0, 1))
        a = sum((p[0] - mx) ** 2 for p in inner) / n + 0.6
        b = sum((p[0] - mx) * (p[1] - my) for p in inner) / n
        d = sum((p[1] - my) ** 2 for p in inner) / n + 0.6
        far = lambda x, y: math.sqrt((d * (x - mx) ** 2 - 2 * b * (x - mx) * (y - my) + a * (y - my) ** 2) / (a * d - b * b))
        inner = [p for p in points if far(*p) < 2.4]
    def belongs(x, y):
        r, g, b, solid = px[x, y]
        return solid and (far(x, y) < 2.6 or x > mx and far(x, y) < 3.9 and luma((r, g, b)) > 100 and r > 1.25 * b)
    return {(x, y) for y in range(h) for x in range(w) if belongs(x, y)}


def attired(image):
    """The shaman in the colours of the Bulwark, his drum as it was, with a brighter star."""
    out, old = coloured(image, northern), image.load()
    for p in drum(image):
        out.putpixel(p, (*(min(255, round(v * (1.2 if star(old[p][:3]) else 0.92))) for v in old[p][:3]), old[p][3]))
    return out


# ---- the commanders

def group(sprite, gid, items):
    """The DEF with a group replaced or added; items: (group, number) of the frames to show."""
    table = dict(sprite["groups"])
    table[gid] = [table[g][n] for g, n in items]
    return dict(sprite, groups=sorted(table.items()))


def confessor(mods, sources):
    archive, town = sources / "kremlin-town.zip", mods / "tears-of-ashan/mods/toa-cathedral-town/content.zip"
    sprite = defio.read_def(read(archive, "/battle/creatures/believer.def"))
    sprite = group(sprite, 4, [(12, 0), (12, 1), (12, 1), (12, 2), (12, 2), (12, 1), (12, 1), (12, 0)])
    def robed(pose):
        pose.figure = coloured(pose.figure, vestments)
        return pose
    sprite = battle(sprite, robed)
    raven = lambda x, y: x < 188 and y < 215
    body, _ = loose(dead(sprite, 5), raven)
    _, away = loose(dead(sprite, 6), raven)
    falling = dying(sprite, [0, 1, 2, 3, 4, 5, together(toppled(body, 28, (208, 266), to=(206, 268)), away), toppled(body, 60, (208, 266), 0.8, 0.9, to=(198, 268)), 8])
    large = framed(cut(picture(read(archive, "/iconsBig/creatures/believer.bmp")), picture(read(archive, "/iconsBig/creatures/backcr.png")),
                       lambda image: coloured(image, vestments)), picture(read(town, "/iconsBig/blankBackground.png")))
    return {"confessor.def": defio.write_def(falling),
            "confessorMap.def": map_figure(sprite, (2,), 47, (64, 64), (43, 62)),
            "confessorLarge.png": saved(large),
            "confessorSmall.png": saved(coloured(picture(read(archive, "/iconsSmall/creatures/believers.bmp")), vestments)),
            "confessorShot.def": read(archive, "/projectile/ravenVolkhv.def"),
            "confessorShot.wav": read(archive, "/BELISHOT.wav")}


def drummer(mods, sources):
    archive, town = sources / "ark-town.zip", mods / "hota/mods/bulwark/content.zip"
    sprite = defio.read_def(read(archive, "/creatures/battle/shaman.def"))
    for shot, cast in ((14, 17), (15, 18), (16, 19)):
        sprite = group(sprite, shot, [(cast, n) for n in range(len(dict(sprite["groups"])[cast]))])
    def dressed(pose):
        pose.figure = attired(pose.figure)
        return scaled(pose, 1.13, (194, 263))
    sprite = battle(sprite, dressed)
    hurt = dead(sprite, 1)
    falling = dying(sprite, [0, 1, toppled(hurt, -26, (182, 264), to=(188, 265)), toppled(hurt, -58, (184, 264), 0.85, 0.95, to=(188, 269)),
                             *[toppled(hurt, -84, (186, 266), 0.66, 0.95, to=(190, 269), cast=False)] * 2])
    scenery = portraits4.scenery_of([picture(read(town, low)) for low in sorted(names(town)) if "/iconslarge/" in low and low.endswith(".png")])
    figure = cut(picture(read(archive, "/creatures/portrait/shaman.bmp")), picture(read(archive, "/ark/creatures/background.bmp")), attired)
    fight = dict(group=12, number=4, height=44, size=(96, 64), ground=(48, 62))
    return {"drummer.def": defio.write_def(falling),
            "drummerMap.def": map_figure(sprite, (2, 1), 44, (96, 64), (48, 62)),
            "drummerRight.png": strike(sprite, right=True, **fight),
            "drummerLeft.png": strike(sprite, right=False, **fight),
            "drummerLarge.png": saved(framed(figure, scenery, (6, 10, 53, 62))),
            "drummerSmall.png": saved(framed(figure, None, (8, 11, 52, 55), (32, 32)))}


def tracker(mods, sources):
    archive, town = mods / "ruins-town/mods/04modern/mods/legacy/content.zip", mods / "ruins-town/content.zip"
    data = read(archive, "/battle/veteranTracker.def")
    large = framed(cut(picture(read(archive, "/portrait/veteranTracker_l.png")), picture(read(archive, "/creatures/portrait/portrait.png"))),
                   picture(read(town, "/creatures/portrait/portrait.png")))
    return {"tracker.def": data,
            "trackerMap.def": map_figure(defio.read_def(data), (2, 2, 1), 50, (64, 64), (43, 62)),
            "trackerLarge.png": saved(large),
            "trackerSmall.png": saved(picture(read(archive, "/portrait/veteranTracker_s.png"))),
            "trackerShot.def": read(archive, "/projectiles/woodball.def")}


def many(sprite, table):
    """The DEF with several groups replaced or added; the frames are all taken from the DEF as it was."""
    old = dict(sprite["groups"])
    return dict(sprite, groups=sorted({**old, **{g: [old[a][n] for a, n in items] for g, items in table.items()}}.items()))


def copies(sprite, pairs):
    """{new group: [(group, number)...]} that shows the whole of another group."""
    table = dict(sprite["groups"])
    return {new: [(old, n) for n in range(len(table[old]))] for new, old in pairs.items()}


def clean(pose, unwanted=lambda c: False, least=0):
    """The pose without the pixels of the colours `unwanted` and then without parts smaller than `least` pixels."""
    figure = pose.figure.copy()
    px, (w, h) = figure.load(), figure.size
    left = set()
    for y in range(h):
        for x in range(w):
            if px[x, y][3]:
                if unwanted(px[x, y][:3]):
                    px[x, y] = (0, 0, 0, 0)
                else:
                    left.add((x, y))
    if least:
        for part in portraits4.parts_of(left):
            if len(part) < least:
                for p in part:
                    px[p] = (0, 0, 0, 0)
    return Pose(figure, pose.shadow, pose.at, pose.ringed)


def toppled(pose, angle, foot, tall=1.0, long=1.0, to=None, cast=True):
    """The pose fallen over: turned round `foot`, a point of the canvas, by `angle` degrees, clockwise above 0. `tall` below 1
    then shortens its height, as of a body that lies on the ground and is seen from above, `long` its length. `to`: where the
    middle and the lowest point of the figure come to lie, so that the body does not jump sideways between two frames of
    the fall; without it the foot stays. `cast`: with the shadow on the ground."""
    k, (w, h) = 4, pose.figure.size
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    px, py = foot[0] - pose.at[0], foot[1] - pose.at[1]
    corners = [((x - px) * c - (y - py) * s, (x - px) * s + (y - py) * c) for x in (0, w) for y in (0, h)]
    x0, x1 = (f(v[0] for v in corners) * long for f in (min, max))
    y0, y1 = (f(v[1] for v in corners) * tall for f in (min, max))
    x0, y0 = math.floor(x0) - 2, math.floor(y0) - 2
    size = math.ceil(x1) + 2 - x0, math.ceil(y1) + 2 - y0
    # each pixel of the result, four times as fine, looks up its place in the pose
    a, b, d, e = c / long / k, s / tall / k, -s / long / k, c / tall / k
    table = a, b, px + x0 * c / long + y0 * s / tall, d, e, py - x0 * s / long + y0 * c / tall
    figure = pose.figure.convert("RGBa").transform((size[0] * k, size[1] * k), Image.Transform.AFFINE, table, Image.Resampling.BICUBIC)
    figure = figure.resize(size, Image.Resampling.BOX).convert("RGBA")
    alpha = figure.getchannel("A").point(lambda v: 255 if v > 118 else 0)
    figure = figure.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, 40, 0)).convert("RGBA")
    figure.putalpha(alpha)
    at = foot[0] + x0, foot[1] + y0
    if to:
        left, _, right, low = alpha.getbbox()
        at = round(to[0] - (left + right) / 2), to[1] - low
    return with_shadow(Pose(figure, Image.new("L", size), at, pose.ringed), max(foot[1], at[1] + alpha.getbbox()[3]) if cast else None)


def with_shadow(pose, ground):
    """The pose with a shadow of the battlefield, straight behind it and a third as high as it is."""
    if ground is None:
        return pose
    alpha, (x0, y0) = pose.figure.getchannel("A").load(), pose.at
    w, h = pose.figure.size
    shape = {(x + x0, y + y0) for y in range(h) for x in range(w) if alpha[x, y]}
    dark = engine.fallen(shape, ground - 2)
    left, right = min(x for x, _ in dark | shape) - 1, max(x for x, _ in dark | shape) + 2
    top, bottom = min(y for _, y in dark | shape) - 1, max(y for _, y in dark | shape) + 2
    figure, shadow = Image.new("RGBA", (right - left, bottom - top)), Image.new("L", (right - left, bottom - top))
    figure.paste(pose.figure, (x0 - left, y0 - top))
    for x, y in dark:
        inner = all((x + i, y + j) in dark for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        shadow.putpixel((x - left, y - top), 255 if inner else 128)
    return Pose(figure, shadow, (left, top), pose.ringed)


def loose(pose, own):
    """The pose in two: without and with only the parts that are not its largest one and for whose middle own(x, y) holds."""
    px, (w, h) = pose.figure.load(), pose.figure.size
    parts = portraits4.parts_of({(x, y) for y in range(h) for x in range(w) if px[x, y][3]})
    away = {p for part in parts[1:] if own(*(sum(v) / len(part) + a for v, a in zip(zip(*part), pose.at))) for p in part}
    out = []
    for wanted in (False, True):
        figure = pose.figure.copy()
        figure.putdata([p if ((n % w, n // w) in away) == wanted else (0, 0, 0, 0) for n, p in enumerate(figure.getdata())])
        out.append(Pose(figure, pose.shadow, pose.at, pose.ringed))
    return out


def together(back, front):
    """Two poses in one, `front` before the other."""
    left, top = (min(a.at[n] for a in (back, front)) for n in (0, 1))
    right, bottom = (max(a.at[n] + a.figure.size[n] for a in (back, front)) for n in (0, 1))
    figure, shadow = Image.new("RGBA", (right - left, bottom - top)), Image.new("L", (right - left, bottom - top))
    for one in (back, front):
        at = one.at[0] - left, one.at[1] - top
        figure.alpha_composite(one.figure, at)
        shadow = ImageChops.lighter(shadow, moved(one.shadow, shadow.size, at))
    return Pose(figure, shadow, (left, top), back.ringed)


def moved(mask, size, at):
    out = Image.new("L", size)
    out.paste(mask, at)
    return out


def dying(sprite, frames):
    """The DEF with another death. frames: numbers of old frames, or new poses."""
    drawn, table = poses(sprite), dict(sprite["groups"])
    top, items = max(drawn) + 1, []                # the added frames get offsets of their own
    for n, one in enumerate(frames):
        if isinstance(one, Pose):
            drawn[top + n] = one
            items.append((f"fall{n:02}.pcx", top + n))
        else:
            items.append(table[5][one])
    old = {off for _, off in table[5]}
    table[5] = items
    if 6 in table:
        table[6] = items
    used = {off for group in table.values() for _, off in group}
    drawn = {off: pose for off, pose in drawn.items() if off in used or off not in old}
    palette, canvases = indexed(drawn, (sprite["w"], sprite["h"]))
    return dict(sprite, palette=palette, groups=sorted(table.items()),
                frames={off: (sprite["w"], sprite["h"], px) for off, px in canvases.items()})


def dead(sprite, number):
    """A pose of the death as it is."""
    return poses(sprite)[dict(sprite["groups"])[5][number][1]]


CREATURES = {"castle": range(0, 14), "rampart": range(14, 28), "tower": range(28, 42), "necropolis": range(56, 70),
             "dungeon": range(70, 84), "stronghold": range(84, 98),
             "conflux": (*range(112, 116), 118, 119, 120, 121, 123, 125, 127, 129, 130, 131)}


@functools.lru_cache(maxsize=None)
def core_scenery(town):
    """What stands behind the units of a town of the game on their portraits."""
    sprite = defio.read_def(lod.read("TWCRPORT.def"))
    items = dict(sprite["groups"])[0]
    images = []
    for number in CREATURES[town]:
        w, h, px = sprite["frames"][items[number + 2][1]]
        image = Image.new("RGB", (w, h))
        image.putdata([sprite["palette"][i] for i in px])
        images.append(image)
    scenery = portraits4.scenery_of(images)
    calm = scenery.filter(ImageFilter.MedianFilter(3))          # single pixels of the units stay behind in the sky
    speck = [max(abs(p - q) for p, q in zip(a, b)) > 70 for a, b in zip(scenery.getdata(), calm.getdata())]
    scenery.putdata([b if odd else a for a, b, odd in zip(scenery.getdata(), calm.getdata(), speck)])
    return scenery


def kremlin(sources, name, scenery):
    """The large portrait of a unit of Kremlin Expansion in front of another scenery."""
    archive = sources / "kremlin-town.zip"
    figure = cut(picture(read(archive, f"/iconsBig/creatures/{name}.png")), picture(read(archive, "/iconsBig/creatures/backcr.png")), limit=30)
    return saved(framed(figure, scenery))


def standing(sprite, group, number):
    """A battle frame as one picture of the size of the canvas."""
    canvas = Image.new("RGBA", (sprite["w"], sprite["h"]))
    pose = poses(sprite)[dict(sprite["groups"])[group][number][1]]
    canvas.paste(pose.figure, pose.at)
    return canvas


def busts(name, figure, scenery, large, small, light=1.0):
    """Both portraits of a commander, his head and shoulders cut out of `figure` as on the portraits of the game's own
    units. large, small: left, top and width of the part shown. light: below 1 the middle tones get brighter."""
    if light != 1:
        figure = coloured(figure, lambda c: [255 * (v / 255) ** light * 1.05 for v in c])
    x, y, w = large
    u, v, side = small
    little = clean(Pose(framed(figure, None, (u, v, u + side, v + side), (32, 32)), None, None, False), least=60).figure
    solid = {(n % 32, n // 32) for n, p in enumerate(little.getdata()) if p[3]}
    for a, b in solid:                      # the black line of the game's icons, where the light does not reach
        for q in ((a - 1, b), (a, b + 1), (a - 1, b + 1)):
            if q not in solid and q[0] >= 0 and q[1] < 32:
                little.putpixel(q, (12, 8, 8, 255))
    return {f"{name}Large.png": saved(framed(figure, scenery, (x, y, x + w, y + w * 64 / 58), (58, 64), 110)),
            f"{name}Small.png": saved(little)}


def painted(name, scenery):
    """Both portraits of a commander whose battle figure has no face that could be seen on an icon: made from a painting
    or a sculpture, see painted/sources.txt."""
    figure = Image.open(PAINTED / f"{name}Large.png").convert("RGBA")
    scenery = scenery.convert("RGBA")
    edge = figure.getchannel("A").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: v // 2)
    scenery = Image.composite(Image.new("RGBA", scenery.size, (12, 10, 10, 255)), scenery, edge)     # the thin shade of the game's portraits
    scenery.alpha_composite(figure)
    large = scenery.convert("RGB").quantize(160, dither=Image.Dither.NONE).convert("RGB")
    return {f"{name}Large.png": saved(large), f"{name}Small.png": (PAINTED / f"{name}Small.png").read_bytes()}


def paladin(mods, sources):
    archive = sources / "kremlin-town.zip"
    sprite = defio.read_def(read(archive, "/battle/creatures/Volot.def"))
    axe = [(1, n) for n in (0, 1, 2, 3, 4, 5, 6, 14, 15, 16)]          # he only stood there while casting
    sprite = many(sprite, {17: axe, 18: axe, 19: axe, **copies(sprite, {14: 11, 15: 12, 16: 13})})
    cyan = lambda c: c[0] < 120 and c[1] > 1.6 * c[0] and c[2] > 1.6 * c[0] and c[1] > 90
    sprite = battle(sprite, lambda pose: scaled(clean(pose, cyan), 0.93, (207, 266), (197, 264)))
    return {"paladin.def": defio.write_def(sprite),
            "paladinLarge.png": kremlin(sources, "volot", core_scenery("castle")),
            "paladinSmall.png": saved(picture(read(archive, "/iconsSmall/creatures/volot.bmp")))}


def leshy(mods, sources):
    data = read(sources / "kremlin-town.zip", "/rusichi/leshiy.def")
    return {"leshy.def": data, **busts("leshy", standing(defio.read_def(data), 14, 0), core_scenery("rampart"), (168, 162, 46), (169, 165, 39), 0.9)}


def wolverine(mods, sources):
    data = read(sources / "kremlin-town.zip", "/battle/creatures/Rosomaha.def")
    return {"wolverine.def": data, **painted("wolverine", core_scenery("stronghold"))}


def alconost(mods, sources):
    archive = sources / "kremlin-town.zip"
    sprite = defio.read_def(read(archive, "/battle/creatures/alconost.def"))
    sprite = many(sprite, {4: [(1, n) for n in (0, 1, 2, 3, 4, 4, 4, 3, 2, 1, 0)], **copies(sprite, {14: 11, 15: 12, 16: 13, 17: 11, 18: 12, 19: 13})})
    hurt = dead(sprite, 3)
    falling = dying(sprite, [0, 1, 2, 3, toppled(hurt, -28, (184, 268), to=(182, 274)), toppled(hurt, -58, (186, 264), 0.7, 0.95, to=(186, 275)),
                             *[toppled(hurt, -88, (186, 268), 0.52, 0.88, to=(190, 270), cast=False)] * 2])
    return {"alconost.def": defio.write_def(falling),
            **painted("alconost", core_scenery("conflux")),
            **{f"alconost{to}.wav": read(archive, f"/kremlin/SIR{name}.wav")
               for to, name in (("Attack", "ATTK"), ("Defend", "DFND"), ("Killed", "KILL"), ("Wince", "WNCE"))}}


def smith(mods, sources):
    archive, town = sources / "kremlin-town.zip", mods / "highlands-town/Mods/04modern/content.zip"
    sprite = defio.read_def(read(archive, "/battle/creatures/kuznets.def"))
    raised = [(1, n) for n in (0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14)]
    sprite = many(sprite, {17: raised, 18: raised, 19: raised})
    sprite = battle(sprite, lambda pose: scaled(pose, 1.125, (194, 264)))
    kneeling = dead(sprite, 4)
    falling = dying(sprite, [0, 1, 2, 3, 4, toppled(kneeling, 26, (218, 264), to=(205, 266)), toppled(kneeling, 54, (214, 268), 0.7, 0.92, to=(210, 270)), 6, 7])
    scenery = portraits4.scenery_of([picture(read(town, low)) for low in sorted(names(town)) if "/iconsbig/creatures/" in low and low.endswith(".png")])
    return {"smith.def": defio.write_def(falling),
            "smithMap.def": map_figure(sprite, (2, 1), 46, (64, 64), (43, 62)),
            **busts("smith", standing(sprite, 2, 0), scenery, (173, 163, 51), (175, 166, 38)),
            "smithShot.def": read(archive, "/projectile/blacksmpr.def")}


def sorceress(mods, sources):
    archive = sources / "nevermore-town.zip"
    sprite = defio.read_def(read(archive, "/battle/6lvl_empat.def"))
    still, glide = [(2, 0)], [(1, n) for n in (1, 1, 2, 2, 2, 2, 1, 1)]
    # without her ball, her rune circle and the burst of light in which she dies
    sprite = many(sprite, {0: glide, 1: [(1, n) for n in (0, 1, 2, 2, 2, 2, 2, 2, 1, 0)], 4: [(15, n) for n in (0, 1, 2, 3, 3, 3, 3, 2, 1, 0)],
                           5: [(5, n) for n in (0, 1)], 7: still, 8: still, 9: still, 10: still, 20: still, 21: still,
                           **copies(sprite, {11: 14, 12: 15, 13: 16, 17: 14, 18: 15, 19: 16})})
    table = dict(sprite["groups"])
    dotted = {off for g in (3, 4, 14, 15, 16) for _, off in table[g]} | {off for _, off in table[5][:2]}
    drawn = {off: without_dots(pose) if off in dotted else pose for off, pose in poses(sprite).items()}
    palette, canvases = indexed(drawn, (sprite["w"], sprite["h"]))
    sprite = dict(sprite, palette=palette, frames={off: (sprite["w"], sprite["h"], px) for off, px in canvases.items()})
    hurt = dead(sprite, 1)
    falling = dying(sprite, [0, 1, toppled(hurt, -30, (196, 266), to=(188, 267)), toppled(hurt, -60, (196, 266), 0.8, 0.9, to=(190, 269)),
                             *[toppled(hurt, -86, (196, 266), 0.55, 0.85, to=(194, 269), cast=False)] * 2])
    return {"sorceress.def": defio.write_def(falling),
            **busts("sorceress", standing(sprite, 2, 0), core_scenery("dungeon"), (175, 170, 40), (177, 172, 38), 0.75),
            "sorceressShot.def": read(sources / "kremlin-town.zip", "/projectile/tw_short.def"),
            **{f"sorceress{to}.wav": read(archive, f"/nevermore/LVL6{name}.wav")
               for to, name in (("Attack", "ATTK"), ("Defend", "DFND"), ("Move", "MOVE"), ("Shoot", "SHOT"), ("Wince", "WNCE"))}}


def without_dots(pose):
    """The Empath without the pink and white dots that circle round her: what is bright or coloured and lies off her body."""
    figure = pose.figure.copy()
    pink = lambda p: max(p[:3]) > 175 and p[1] > 95 and min(p[0], p[2]) - p[1] > 18       # nothing on her body is as bright and as pink
    figure.putdata([(0, 0, 0, 0) if pink(p) else p for p in figure.getdata()])
    alpha = figure.getchannel("A")
    body = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
    def kept(p, inside):
        high, low = max(p[:3]), min(p[:3])
        return inside or not (high > 215 or high > 90 and high - low > 0.35 * high)
    figure.putdata([p if p[3] and kept(p, inside) else (0, 0, 0, 0) for p, inside in zip(figure.getdata(), body.getdata())])
    return clean(Pose(figure, pose.shadow, pose.at, pose.ringed), least=7)


def lady(mods, sources):
    archive = sources / "cradle-town.zip"
    sprite = dict(defio.read_def(read(archive, "/battle/lvl2up.def")), h=400)
    sprite = many(sprite, copies(sprite, {14: 11, 15: 12, 16: 13}))
    sprite = battle(sprite, lambda pose: scaled(pose, 1.1, (196, 264)))
    return {"lady.def": defio.write_def(sprite), **painted("lady", core_scenery("necropolis")),
            "ladyShot.def": read(archive, "/projectiles/missile5lvla.def"),
            **{f"lady{to}.wav": read(archive, f"/cradle/LVL2{name}.wav") for to, name in (("Attack", "ATTK"), ("Killed", "DIE"), ("Wince", "DMG"))}}


def asmodeus(mods, sources):
    archive, voices = mods / "tears-of-ashan/mods/toa-sanctuary-town/content.zip", mods / "tears-of-ashan/mods/toa-ashan-sounds/content.zip"
    sprite = defio.read_def(read(archive, "/inferno/battle/asmodeus.def"))
    sprite = battle(sprite, lambda pose: scaled(pose, 0.87, (207, 264), (197, 264)))
    return {"asmodeus.def": defio.write_def(sprite),
            "asmodeusLarge.png": read(archive, "/inferno/iconsbig/asmodeus.png"),
            "asmodeusSmall.png": busts("asmodeus", standing(sprite, 2, 0), None, (176, 163, 44), (182, 164, 36), 0.65)["asmodeusSmall.png"],
            **{f"asmodeus{to}.mp3": read(voices, f"/{name}.mp3") for to, name in (
                ("Attack", "pitLord/Balor_attack"), ("Killed", "pitLord/Balor_death"), ("Move", "pitFiend/PitFiend_move"), ("Wince", "pitLord/Balor_Hit"))}}


QUEEN_BUST = [(17, 8), (22, 5), (29, 5), (34, 9), (36, 16), (38, 24), (42, 28), (58, 20), (58, 64), (0, 64), (0, 40), (11, 35), (12, 24), (13, 14)]


def queen(mods, sources):
    archive = mods / "tears-of-ashan/mods/toa-sanctuary-town/content.zip"
    pictures = [picture(read(archive, low)) for low in sorted(names(archive)) if "/sanctuary/iconsbig/" in low and low.endswith(".png")]
    figure = cut(picture(read(archive, "/sanctuary/iconsbig/lvl5Up.png")), portraits4.scenery_of(pictures), lambda image: coloured(image, icy), 40)
    outline = Image.new("L", figure.size)           # without the white light behind her head
    ImageDraw.Draw(outline).polygon(QUEEN_BUST, fill=255)
    figure.putalpha(ImageChops.multiply(filled(figure.getchannel("A")), outline))
    return {"queen.def": read(archive, "/sanctuary/battle/lvl5Up.def"),
            **busts("queen", figure, core_scenery("tower"), (6, 2, 44), (10, 2, 35)),
            **{f"queen{to}.mp3": read(archive, f"/snowMaiden/{name}.mp3") for to, name in (
                ("Attack", "attack"), ("Defend", "defend"), ("Killed", "death"), ("Move", "move"), ("Shoot", "shoot"), ("Wince", "hit"))}}


def filled(alpha):
    """A mask without its holes."""
    w, h = alpha.size
    around = Image.new("L", (w + 2, h + 2))
    around.paste(alpha.point(lambda v: 255 if v > 127 else 0), (1, 1))
    ImageDraw.floodfill(around, (0, 0), 128)
    return ImageChops.lighter(alpha, around.crop((1, 1, w + 1, h + 1)).point(lambda v: 255 if v == 0 else 0))


def icy(c):
    """The shining cyan of her portrait in the grey blue of the figure, dark enough for the face to stand out."""
    return FROST(max(0, (luma(c) - 60) / 195) ** 2.4)


def mole(mods, sources):
    archive = mods / "preserve-town/Mods/classic/content.zip"
    sprite = defio.read_def(read(archive, "/battle/creatures/C4HDru.def"))
    # he shoots with the orb of his staff, without the ball of noise that hides his face
    sprite = many(sprite, {14: [(14, n) for n in (0, 1, 2, 3, 4, 4, 4, 4, 11, 12, 13, 14)], 15: [(15, n) for n in (0, 1, 2, 3, 3, 3, 3, 10, 11, 12)],
                           16: [(16, n) for n in (0, 1, 2, 3, 4, 4, 4, 4, 11, 12, 13)]})
    # copied: validation shows a mod only the files of its hard dependencies, and the Preserve is a soft one
    voices = mods / "preserve-town/content.zip"
    return {**{f"mole{to}.wav": read(voices, f"/preserve/S170{name}.wav") for to, name in
               (("Attack", "ATTK"), ("Defend", "DFND"), ("Killed", "KILL"), ("Move", "MOVE"), ("Wince", "WNCE"), ("Shoot", "SHOT"))},
            "mole.def": defio.write_def(sprite),
            "moleLarge.png": saved(picture(read(archive, "/iconsBig/creatures/CPrL170P.png"))),
            "moleSmall.png": saved(picture(read(archive, "/iconsSmall/creatures/CPRS170P.png")))}


def demon(mods, sources):
    archive = mods / "asylum-town/content.zip"
    def nightly(pose):
        pose.figure = coloured(pose.figure, dusk)
        return pose
    sprite = defio.read_def(read(archive, "/asylum/battle/creatures/acommander.def"))
    scenery = portraits4.scenery_of([picture(read(archive, low)) for low in sorted(names(archive))
                                     if low.startswith("sprites/asylum/iconsbig/creatures/cprl") and low.endswith(".png")])
    figure = coloured(standing(sprite, 13, 1), lambda c: dusk([128 + (v - 128) * 1.5 + 34 for v in c]))
    return {"demon.def": defio.write_def(battle(sprite, nightly)), **busts("demon", figure, scenery, (166, 161, 44), (167, 162, 39))}


def dusk(c):
    """Brown skin becomes dark violet, its lights stay pale. Eyes and teeth keep their colour."""
    h, s, _ = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    if h > 0.17 or s < 0.12:
        return c
    return tuple(0.8 * a + 0.2 * b * 0.85 for a, b in zip(VIOLET(min(1, max(0, luma(c) / 190))), c))


COMMANDERS = (tracker, confessor, drummer, paladin, leshy, queen, asmodeus, lady, sorceress, wolverine, alconost, smith, mole, demon)


def build(mods, sources):
    """mods: the Mods folder of the game; sources: the folder with the archives. -> {path under content/: bytes}"""
    mods, sources = Path(mods), Path(sources)
    lod.PATH[0] = lod.PATH[0] or mods.parent / "Data/H3sprite.lod"
    return {f"{'sounds' if name.endswith(('.wav', '.mp3')) else 'sprites'}/{FOLDER}{name}": data
            for make in COMMANDERS for name, data in make(mods, sources).items()}
