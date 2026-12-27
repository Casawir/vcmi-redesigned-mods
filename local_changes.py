"""Put our changes into third-party mods that were just downloaded.

    python3 -I local_changes.py MODS

MODS is the game's Mods directory. A mod that is not installed is skipped. Running it again changes nothing.
The texts of our own mod, antagarich-reforged, are in its submods and not here.
- Polish texts from polskie/pliki, and their entry in the mod.json,
- Polish names and descriptions from polskie/nazwy.json,
- hota: the Community Expansion depends on Cove,
- tears-of-ashan: the chances of the guards of the temple of Uriel, and no adventure map sounds of its own,
- wog-commanders: the commanders of Wake of Gods as a mod of their own, made from wake-of-gods.zip, because Tears of
  Ashan does not work with Wake of Gods. The archive is in the directory gen.py reads (VCMI_ART_SOURCES).
"""
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# -I keeps the script's directory off the import path
sys.path.insert(0, str(HERE))
from apply_updates import REMOVED_SOUNDS, read_json, rewrite_zip, write_json  # noqa: E402

SOURCES = Path(os.environ.get("VCMI_ART_SOURCES") or Path.home() / ".cache/vcmi-mods-sources")
# later versions have a config/commanders.json, which would replace the game's own file
WOG = "https://github.com/vcmi-mods/wake-of-gods/archive/5b852110a7e1c4c988e82c7c7db51f853e7e1889.zip"
URIEL = ("tears-of-ashan/mods/toa-boss-encounters/content.zip", "config/banks/urielBossBank.json")


def put_texts(mods):
    files = HERE / "polskie/pliki"
    for source in sorted(files.rglob("polish-local.json")):
        ref = source.relative_to(files)
        root = mods / ref.parents[2]  # .../Content/translation/polish-local.json
        if not (root / "mod.json").exists():
            print(f"  not installed: {ref.parents[2]}")
            continue
        write_json(mods / ref, read_json(source))
        info = read_json(root / "mod.json")
        listed = info.setdefault("polish", {}).setdefault("translations", [])
        if "translation/polish-local.json" not in listed:
            listed.append("translation/polish-local.json")
            write_json(root / "mod.json", info)


def put_names(mods):
    for ref, ours in read_json(HERE / "polskie/nazwy.json").items():
        if not (mods / ref).exists():
            print(f"  not installed: {ref}")
            continue
        info = read_json(mods / ref)
        polish = info.setdefault("polish", {})
        if any(polish.get(key) != value for key, value in ours.items()):
            polish.update(ours)
            write_json(mods / ref, info)


def need_cove(mods):
    path = mods / "hota/mods/supplementary/mod.json"
    if not path.exists():
        return
    info = read_json(path)
    if "hota.cove" not in [d.lower() for d in info["depends"]]:
        info["depends"].append("hota.cove")
        write_json(path, info)


def fix_temple_chances(mods):
    """The third and the fourth army both have the chance 40-60, and no army has 60-80."""
    archive, name = URIEL
    path = mods / archive
    if not path.exists():
        return
    with zipfile.ZipFile(path) as z:
        config = json.loads(z.read(name).decode("utf-8-sig"))
    rewards = config["core:creatureBank"]["types"]["urielBossBank"]["rewards"]
    chances = [(r["appearChance"]["min"], r["appearChance"]["max"]) for r in rewards]
    if (60, 80) in chances:
        return
    if chances.count((40, 60)) != 2:
        sys.exit(f"{archive}: {name} has the chances {chances}, not the ones this change was made for")
    rewards[len(chances) - 1 - chances[::-1].index((40, 60))]["appearChance"] = {"min": 60, "max": 80}
    rewrite_zip(path, replace={name: json.dumps(config, indent="\t").encode()})


def drop_sounds(mods):
    for archive, sounds in REMOVED_SOUNDS.items():
        path = mods / archive
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            present = set(z.namelist()) & set(sounds)
        if present:
            rewrite_zip(path, drop=present)


def make_commanders(mods):
    target = mods / "wog-commanders"
    if target.exists():
        return
    archive = SOURCES / "wake-of-gods.zip"
    if not archive.exists():
        print(f"  no commanders: wog-commanders is made from {archive}, download {WOG}")
        return
    with tempfile.TemporaryDirectory(dir=mods.resolve().parent) as folder, zipfile.ZipFile(archive) as z:
        inside = [name for name in z.namelist() if name.split("/")[1:3] == ["Mods", "Commanders"]]
        z.extractall(folder, inside)
        built = Path(folder, inside[0].split("/")[0], "Mods/Commanders")
        for path in built.rglob("*.json"):
            text = path.read_bytes()
            path.write_bytes(text.replace(b'"wake-of-gods.commanders:', b'"wog-commanders:'))
        info = read_json(built / "mod.json")
        info["name"] = "Commanders (standalone)"
        info["description"] = "Commanders from WoG, without the rest of the WoG mod."
        info["polish"].update(name="Dowódcy (bez WoG)", description="Dowódcy z WoG bez reszty moda.")
        info["softDepends"].remove("wake-of-gods.artifacts")
        info["conflicts"] = ["wake-of-gods"]
        write_json(built / "mod.json", info)
        built.rename(target)


def main():
    if len(sys.argv) != 2 or not (mods := Path(sys.argv[1])).is_dir():
        sys.exit(__doc__)
    put_texts(mods)
    put_names(mods)
    need_cove(mods)
    fix_temple_chances(mods)
    drop_sounds(mods)
    make_commanders(mods)


if __name__ == "__main__":
    main()
