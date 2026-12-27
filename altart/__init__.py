"""Adds a new element to the recoloured alternative units of Highlands, Ruins, Cathedral, Factory,
Bulwark, Asylum and Preserve.

gen.py calls setup() and then sprite(), frame(), map_sprite(), fight() and icons(). The elements are cut out of the
player's own game files when the generator runs; the only picture kept here is axe.png, a CC0 photograph (see axe.txt).

- pieces.py, lod.py, defio.py: horns, wings, feathers and flames cut out of game pictures; reading and writing DEFs
- engine.py: how an element is put on a battle frame: one light, one outline, a shadow where it touches the unit
- units.py: Rune axeman, Raging kelpie and Penitent knight in battle; highlands.py: Huskarl, Jarl, Arena champion and
  the town's own Flame gladiator; more.py: the other units of these three towns; hota.py: Factory and Bulwark;
  wilds.py: Asylum and Preserve; repaint.py: the two units of Preserve made only of their own pixels
- figures.py: the elements of hota.py and wilds.py on the adventure map
- souleater.py: the Soul Eater of the Asylum and its two related units, drawn from nothing; gen.py calls it directly
- anchors.json: where the head (or neck) is on each battle frame, as [x, y, angle, view]; view: "" side, "f" front,
  "b" back, "t" top, "q" half front, "d" lying, "c" only the cloak shows, "h" hidden (nothing is added);
  the two flail fighters have the ball of the flail as the fifth and sixth number;
  the sabretooth has the root of the near fang, measured from the head, and the degrees by which the fang points back
- portraits.py and portraits2.py to portraits5.py: the same for the large portraits; the small ones are cut out of the
  large ones, those in ICON_FROM_BATTLE out of the battle picture
"""
import functools
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from . import defio, engine, figures, highlands, hota, lod, more, repaint, units, wilds
from . import portraits, portraits2, portraits3, portraits4, portraits5

SPRITES = {**units.UNITS, **more.UNITS, **highlands.UNITS, **hota.UNITS, **wilds.UNITS, **repaint.UNITS}
UNITS = frozenset(SPRITES)
ANCHORS = json.loads((Path(__file__).parent / "anchors.json").read_text())
ANCHORS["arenaChampion"] = ANCHORS["flameGladiator"]    # the same body
ALWAYS = "oathCrusader", "dreadMare", "venomDancer"       # these also change colours, wherever the head is
# for these icons() takes a portrait that is repainted all over
OWN_SCENERY = frozenset(portraits4.LARGE) | frozenset(portraits5.LARGE) | frozenset(repaint.UNITS)
ON_MAP = frozenset(highlands.ON_MAP) | frozenset(figures.FIGURES)
ICON_FROM_BATTLE = {"huskarl": ("2.0", 176, 194, 40), "jarl": ("2.0", 176, 167, 44), "flameGladiator": ("5.4", 190, 199, 44),
                    "arenaChampion": ("5.4", 190, 199, 44), "nightWarden": ("2.0", 177, 184, 40),
                    "starWalker": ("2.0", 206, 172, 50)}     # frame, corner and side of the part shown


def setup(h3sprite):
    """h3sprite: path of the installed game's H3sprite.lod."""
    lod.PATH[0] = h3sprite


class Town:
    """Pictures of the town's own creatures. read(name) returns a file of the town mod, animation(creature) the bytes
    of a creature's battle DEF; scenery is the background of the town's portraits."""

    ROLES = {"cockatrice": "venomCockatrice", "warrior": "tribalWarrior", "tormentor": "tormentor"}

    def __init__(self, read, animation, scenery):
        self.read, self.animation, self.scenery = read, animation, scenery

    def picture(self, name):
        return opened(self.read(name))

    @functools.lru_cache(maxsize=None)
    def sheet(self, creature):
        return defio.read_def(self.animation(creature))

    def burning(self, key):
        """The frame of the town's Flame gladiator with all of its fire."""
        d = self.sheet("bflameglad")
        group, number = map(int, key.split("."))
        w, h, px = d["frames"][dict(d["groups"])[group][number][1]]
        return engine.Layer(w, h, px, d["palette"])

    @functools.lru_cache(maxsize=None)
    def pose(self, role, group=2, number=0):
        """A battle picture of another unit of the town, without its shadow and outline."""
        return self.frame(self.ROLES[role], group, number)

    def frame(self, creature, group, number):
        """The same for any unit; an alternative unit means the one it is made from. The frames of a group go round."""
        d = self.sheet(creature)
        return picture_of(d, group, number % len(dict(d["groups"])[group]))

    def poses(self, alt_id):
        """pose() for the function that draws `alt_id`: the role "other" is the unit itself before repainting."""
        def pose(role, group=2, number=0):
            return self.frame(alt_id, group, number) if role == "other" else self.pose(role, group, number)
        return pose


def picture_of(d, group, number):
    """A frame of a read DEF without its shadow and outline."""
    w, h, px = d["frames"][dict(d["groups"])[group][number][1]]
    im = Image.new("RGBA", (w, h))
    im.putdata([(*d["palette"][i], 255) if i > 7 else (0, 0, 0, 0) for i in px])
    return im


def opened(data):
    return Image.open(io.BytesIO(data)).convert("RGBA")


def png(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def draw(alt_id, key, layer, plain, town):
    """key: "group.number" of the frame; layer: the recoloured frame, drawn on; plain: the frame before recolouring."""
    if alt_id in units.UNITS:
        portraits.SCENERY[0] = town.scenery     # the kelpie's antlers are cut out of a portrait
        units.UNITS[alt_id](key, layer, plain, *([town.picture] if alt_id == "ragingKelpie" else []))
        return
    at = ANCHORS.get(alt_id, {}).get(key)
    if alt_id in ANCHORS and (at is None or at[3] == "h" and len(at) == 4) and alt_id not in ALWAYS:
        return
    burning = town.burning(key) if alt_id in highlands.FLAILS else None
    SPRITES[alt_id](key, layer, plain, SimpleNamespace(at=at, pose=town.poses(alt_id), burning=burning, small=False))


def cleaned(alt_id, original, town):
    """The battle DEF the unit is drawn from: the original, or for the flail fighters the same without its fire."""
    if alt_id not in highlands.FLAILS:
        return original
    return defio.write_def(highlands.without_fire(defio.read_def(original), town.sheet("bgladiator")))


def map_sprite(alt_id, original, recoloured, town):
    """The same as sprite() for the figure on the adventure map."""
    before, after = defio.read_def(original), defio.read_def(recoloured)
    layers, first = {}, None
    for number, (off, (w, h, px)) in enumerate(after["frames"].items()):
        layers[off] = engine.Layer(w, h, bytearray(px), after["palette"])
        plain = engine.Layer(w, h, before["frames"][off][2], before["palette"])
        first = first or plain
        if alt_id in figures.FIGURES:
            figures.figure(alt_id, layers[off], plain, town.poses(alt_id), number, first)
        else:
            highlands.ON_MAP[alt_id](layers[off], plain)
    return engine.finish(after, layers, repaint.SLOTS.get(alt_id, 24))


def fight(alt_id, original, recoloured, town, mirrored):
    """The same for the picture of a fight on the adventure map. mirrored: the unit looks to the left."""
    layer = indexed(recoloured)
    figures.figure(alt_id, layer, indexed(original), town.poses(alt_id), fight=True, mirrored=mirrored)
    return written(layer, 24) if layer.changed else recoloured


def sprite(alt_id, original, recoloured, town):
    """original, recoloured: bytes of the unit's battle DEF before and after recolouring."""
    before, after = defio.read_def(original), defio.read_def(recoloured)
    layers = {}
    for group, items in after["groups"]:
        for number, (_, off) in enumerate(items):
            if off not in layers:
                w, h, px = after["frames"][off]
                layers[off] = engine.Layer(w, h, bytearray(px), after["palette"])
                plain = engine.Layer(w, h, before["frames"][off][2], before["palette"])
                draw(alt_id, f"{group}.{number}", layers[off], plain, town)
    return engine.finish(after, layers, repaint.SLOTS.get(alt_id, 48))


def indexed(data):
    """A PNG frame that uses the palette of a DEF: its first eight colours stand for shadow and outline."""
    image = Image.open(io.BytesIO(data))
    values = image.getpalette()
    palette = [tuple(values[i:i + 3]) for i in range(0, len(values), 3)]
    return engine.Layer(*image.size, bytearray(image.tobytes()), palette + [(0, 0, 0)] * (256 - len(palette)))


def written(layer, slots=48):
    """The PNG of a frame read by indexed()."""
    palette = engine.settle(layer.palette, {0: layer}, slots)
    image = Image.frombytes("P", (layer.w, layer.h), bytes(layer.px))
    image.putpalette([v for colour in palette for v in colour])
    return png(image)


def frame(alt_id, key, original, recoloured, town):
    """The same for one frame of an animation made of PNG files."""
    if Image.open(io.BytesIO(recoloured)).mode == "P":
        layer = indexed(recoloured)
        draw(alt_id, key, layer, indexed(original), town)
        return written(layer) if layer.changed else recoloured
    layer = engine.Frame(opened(recoloured))
    draw(alt_id, key, layer, engine.Frame(opened(original)), town)
    return png(layer.result())


def icons(alt_id, original, recoloured, town, battle=None):
    """original, recoloured: the large portrait before and after recolouring; battle: the finished battle DEF.
    Returns the large and the small portrait."""
    portraits2.POSE[0] = town.pose
    large, small = portraits.decorate(alt_id, opened(original), opened(recoloured), town.scenery, town.picture)
    if alt_id in ICON_FROM_BATTLE:
        key, x, y, side = ICON_FROM_BATTLE[alt_id]
        unit = picture_of(defio.read_def(battle), *map(int, key.split(".")))
        small = portraits.reduced(unit, unit.getchannel("A"), (x, y, x + side, y + side))
    return png(large), png(small)
