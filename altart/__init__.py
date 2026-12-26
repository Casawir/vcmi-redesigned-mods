"""Adds a new element to the recoloured alternative units of Highlands, Ruins and Cathedral.

gen.py calls setup() and then sprite(), frame() and icons(). The elements are cut out of the player's own game
files when the generator runs; the only picture kept here is axe.png, a CC0 photograph (see axe.txt).

- pieces.py, lod.py, defio.py: horns, wings, feathers and flames cut out of game pictures; reading and writing DEFs
- engine.py: how an element is put on a battle frame: one light, one outline, a shadow where it touches the unit
- units.py: Rune axeman, Raging kelpie and Penitent knight in battle; more.py: the other units
- anchors.json: where the head (or neck) is on each battle frame, as [x, y, angle, view]; view: "" side, "f" front,
  "b" back, "t" top, "d" lying, "h" hidden (nothing is added)
- portraits.py, portraits2.py: the same for the large portraits; the small ones are cut out of the large ones
"""
import functools
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from . import defio, engine, lod, more, portraits, portraits2, units

SPRITES = {**units.UNITS, **more.UNITS}
UNITS = frozenset(SPRITES)
ANCHORS = json.loads((Path(__file__).parent / "anchors.json").read_text())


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

    @functools.lru_cache(maxsize=None)
    def pose(self, role, group=2, number=0):
        """A battle picture of another unit of the town, without its shadow and outline."""
        d = self.sheet(self.ROLES[role])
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
    if alt_id in ANCHORS and (at is None or at[3] == "h"):
        return
    SPRITES[alt_id](key, layer, plain, SimpleNamespace(at=at, pose=town.pose, key=key))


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
    return engine.finish(after, layers)


def frame(alt_id, key, original, recoloured, town):
    """The same for one frame of an animation made of PNG files."""
    layer = engine.Frame(opened(recoloured))
    draw(alt_id, key, layer, engine.Frame(opened(original)), town)
    return png(layer.result())


def icons(alt_id, original, recoloured, town):
    """original, recoloured: the large portrait before and after recolouring.
    Returns the large and the small portrait."""
    portraits2.POSE[0] = town.pose
    return [png(im) for im in portraits.decorate(alt_id, opened(original), opened(recoloured), town.scenery, town.picture)]
