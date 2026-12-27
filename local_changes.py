"""Put our changes into third-party mods that were just downloaded.

    python3 -I local_changes.py MODS

MODS is the game's Mods directory. A mod that is not installed is skipped. Running it again changes nothing.
- Polish texts from polskie/pliki, and their entry in the mod.json,
- Polish names and descriptions from polskie/nazwy.json,
- hota: the Community Expansion depends on Cove,
- tears-of-ashan: the chances of the guards of the temple of Uriel, and no adventure map sounds of its own.
"""
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# -I keeps the script's directory off the import path
sys.path.insert(0, str(HERE))
from apply_updates import REMOVED_SOUNDS, read_json, rewrite_zip, write_json  # noqa: E402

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


def main():
    if len(sys.argv) != 2 or not (mods := Path(sys.argv[1])).is_dir():
        sys.exit(__doc__)
    put_texts(mods)
    put_names(mods)
    need_cove(mods)
    fix_temple_chances(mods)
    drop_sounds(mods)


if __name__ == "__main__":
    main()
