"""The commander of Atlantis: the Pearl Priestess of the Sanctuary of Tears of Ashan, a mermaid with a trident whom no
unit of the installed game uses, as the Sanctuary submod is switched off.

build() returns her battle and map figure, portraits and sounds.
"""
import collections
from pathlib import Path

from PIL import Image, ImageFilter

from . import commanders, defio

FOLDER = "atlantida/commander/"
MOD = "tears-of-ashan/mods/toa-sanctuary-town/content.zip"
# She stands on one hex, as the other commanders do, but her frames are placed for two. The shift keeps her body near
# the middle of the hex and her tail inside the picture of the commander window. The missile offsets of
# commander.json move with it.
SHIFT = -18
# shooting groups of the game (up, straight, down) <- her casting groups
SHOOTING = ((14, 17), (15, 18), (16, 19))
SOUNDS = {"attack": "attack", "defend": "defend", "killed": "death", "move": "move", "wince": "hit", "shoot": "shoot"}


def scenery_of(portraits):
    """The painted scenery the portraits of the town share, inside the frame of the first of them. A pixel is taken
    where three portraits agree; the others, which figures cover on nearly all of them, are filled in."""
    w, h = portraits[0].size
    columns = list(zip(*(list(p.convert("RGB").getdata()) for p in portraits)))
    seen = [collections.Counter(c).most_common(1)[0] for c in columns]
    inner = Image.new("RGB", (w - 2, h - 2))
    for y in range(1, h - 1):
        row = [(x, seen[y * w + x][0]) for x in range(1, w - 1) if seen[y * w + x][1] >= 3]
        if not row:
            inner.paste(inner.crop((0, y - 2, w - 2, y - 1)), (0, y - 1))
            continue
        for x in range(1, w - 1):
            left = next(((i, c) for i, c in reversed(row) if i <= x), row[0])
            right = next(((i, c) for i, c in row if i >= x), row[-1])
            t = (x - left[0]) / (right[0] - left[0]) if right[0] > left[0] else 0
            inner.putpixel((x - 1, y - 1), tuple(round(a + (b - a) * t) for a, b in zip(left[1], right[1])))
    out = portraits[0].convert("RGB")
    out.paste(inner.filter(ImageFilter.GaussianBlur(1)), (1, 1))
    return out


def build(mods, portraits):
    """mods: the Mods folder; portraits: the large portraits of the town's creatures. -> {path under content/: bytes}"""
    archive = Path(mods) / MOD
    # the second portrait is an upgraded unit's, whose frame is gold
    scenery = scenery_of([portraits[1], portraits[0], *portraits[2:]])
    sprite = defio.read_def(commanders.read(archive, "sprites/creatures/sanctuary/battle/lvl3Up.def"))
    for shot, cast in SHOOTING:
        sprite = commanders.group(sprite, shot, [(cast, n) for n in range(len(dict(sprite["groups"])[cast]))])

    def moved(pose):
        pose.at = (pose.at[0] + SHIFT, pose.at[1])
        return pose

    figure = commanders.standing(sprite, 2, 0)
    files = {f"sprites/{FOLDER}{name}": data
             for name, data in commanders.busts("siren", figure, scenery, (196, 170, 62), (204, 174, 44)).items()}
    files[f"sprites/{FOLDER}siren.def"] = defio.write_def(commanders.battle(sprite, moved))
    files[f"sprites/{FOLDER}sirenMap.def"] = commanders.read(archive, "sprites/creatures/sanctuary/map/lvl3Up.def")
    for event, name in SOUNDS.items():
        files[f"sounds/{FOLDER}siren{event.title()}.mp3"] = commanders.read(archive,
                                                                           f"sounds/creatures/priestess/{name}.mp3")
    return files
