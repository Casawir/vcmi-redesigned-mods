"""The commander of Atlantis: the Pearl Priestess of the Sanctuary of Tears of Ashan, a mermaid with a trident whom no
unit of the installed game uses, as the Sanctuary submod is switched off.

build() returns her battle and map figure, portraits and sounds.
"""
from pathlib import Path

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


def build(mods, scenery):
    """mods: the Mods folder; scenery: what stands behind her on her portrait, with its frame.
    -> {path under content/: bytes}"""
    archive = Path(mods) / MOD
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
