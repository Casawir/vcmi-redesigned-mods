"""Town screen and level 1 dogs of the Cathedral, copied from Cathedral Town by Ben Yan."""
import io
import re
import zipfile

from PIL import Image

from . import defio, lod, renner

ARCHIVES = {"cathedral-town": "1b2fbde4156fe2e3bfa4d7c442d3e31f08bfaabc"}
URL = "https://github.com/vcmi-mods/{name}/archive/{commit}.zip"

# first part of the folder is the one gen.py swaps in as a whole
FOLDER = "balans/cathedral"

# suffix of the buildings' file names: TBCT* pictures, TOCT* borders, TZCT* areas
BUILDINGS = ("MAGE", "MAG2", "MAG3", "MAG4", "MAG5", "TVRN", "CSTL", "CAS2", "CAS3", "HALL", "HAL2", "HAL3",
             "HAL4", "MARK", "SILO", "BLAK", "SPEC", "SPE2", "SPE3", "HRD1", "HRD2", "HRD3", "HRD4", "HOLY",
             *(f"DW_{n}" for n in range(7)), *(f"UP_{n}" for n in range(7)))
DOGS = {"battle/CATHL1L.def", "battle/CATHL1U.def", "map/AVWCATH01.def", "map/AVWCATH02.def",
        "iconsSmall/CRCT001S.png", "iconsSmall/CRCT002S.png",
        "iconsBig/CRCT001.png", "iconsBig/CRCT002.png"}
SOUNDS = ("ATTK", "DFND", "KILL", "MOVE", "WNCE")


def build(sources):
    """-> {path below content/: bytes}"""
    with zipfile.ZipFile(sources / "cathedral-town.zip") as archive:
        names = archive.namelist()

        def read(suffix):
            found = [n for n in names if n.lower().endswith("/" + suffix.lower())]
            if len(found) != 1:
                raise SystemExit(f"cathedral-town.zip: {len(found)} files end with {suffix}, expected 1")
            return archive.read(found[0])

        sprites, town = f"sprites/{FOLDER}", "cathedral/town-screen"
        files = {
            f"{sprites}/town/background.png": read(f"{town}/TBCTBACK.png"),
            f"{sprites}/town/hallBackground.png": read(f"{town}/hallBackground.png"),
            f"{sprites}/town/hall.def": read("cathedral/town-hall.def"),
        }
        for part in BUILDINGS:
            files[f"{sprites}/town/TBCT{part}.def"] = read(f"{town}/buildings/TBCT{part}.def")
            files[f"{sprites}/border/TOCT{part}.png"] = read(f"{town}/buildings-border/TOCT{part}.png")
            files[f"{sprites}/area/TZCT{part}.png"] = read(f"{town}/buildings-area/TZCT{part}.png")
        for name in sorted(DOGS):
            files[f"{sprites}/dogs/{name.split('/')[1]}"] = read(f"cathedral/creatures/{name}")
        for sound in SOUNDS:
            files[f"sounds/{FOLDER}/CCT1{sound}.wav"] = read(f"cathedral/CCT1{sound}.wav")
    return files


def game_icons(h3sprite, side):
    """The specialty pictures of the game itself of this size."""
    sprite = defio.read_def(lod.read(f"un{side}.def", h3sprite))
    for width, height, pixels in sprite["frames"].values():
        if (width, height) == (side, side):
            image = Image.new("RGB", (width, height))
            image.putdata([sprite["palette"][i] for i in pixels])
            yield image


def specialty(archive, battle, h3sprite):
    """Serguei's specialty: the Sleuthhound on the leather of the town's other specialties.
    archive: the Cathedral of Tears of Ashan; battle: the Sleuthhound's battle sprite; h3sprite: the game's H3sprite.lod."""
    figure = renner.unit(battle)
    files = {}
    for size, side in (("large", 44), ("small", 32)):
        town = [Image.open(io.BytesIO(archive.read(name))).convert("RGB") for name in sorted(archive.names)
                if re.match(rf"sprites/heroes/specialty{size}/.+\.png$", name)]
        # the town's figures all hide the middle of the leather, the game's many pictures do not
        back, inside = renner.leather(town), (3, 3, side - 1, side - 1)    # all but the edge of the icon
        back.paste(renner.leather(town + list(game_icons(h3sprite, side))).crop(inside), inside)
        out = io.BytesIO()
        renner.icon(back, figure).save(out, "PNG")
        files[f"sprites/{FOLDER}/specialty/{size}.png"] = out.getvalue()
    return files
