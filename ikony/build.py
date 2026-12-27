"""Builds the icons of new-skills and hero-growth, submods of antagarich-reforged.

    python3 -I ikony/build.py [MODS]

MODS is the game's Mods directory (default: $VCMI_MODS, then the directory of the flatpak version). Beside it must be
the directory Data with H3sprite.lod. No picture of the game or of another mod is in this repository: they are read
from the player's game, and those of other mods are downloaded from github.com/vcmi-mods at a fixed commit.
Only the 161 icons are written; nothing is deleted.
"""
import hashlib
import io
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import game  # noqa: E402
import skills  # noqa: E402
import specs  # noqa: E402

CACHE = Path(os.environ.get("VCMI_ART_SOURCES") or Path.home() / ".cache/vcmi-mods-sources") / "ikony"
REFORGED = "antagarich-reforged"
OUT = {"new-skills": "content/Sprites/noweSkill", "hero-growth": "content/Sprites/rpgSpec"}


def fetch(job):
    """a picture of another mod, from the cache or from GitHub"""
    name, url, digest = job
    path = CACHE / f"{name}.png"
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        return name, path.read_bytes()
    try:
        with urllib.request.urlopen(url, timeout=60) as answer:
            data = answer.read()
    except OSError as e:
        raise ValueError(f"{url}: {e}") from e
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{url}: not the expected picture")
    write(path, data)
    return name, data


def write(path, data):
    """the file is replaced only once the new one is complete"""
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    new.write_bytes(data)
    new.replace(path)


def sources():
    with open(HERE / "sources.json", encoding="utf-8") as f:
        mods = json.load(f)
    jobs = [(name, f"https://raw.githubusercontent.com/vcmi-mods/{repo}/{mod['commit']}/{path}", digest)
            for repo, mod in mods.items() for name, (path, digest) in mod["files"].items()]
    with ThreadPoolExecutor(8) as pool:
        return dict(pool.map(fetch, jobs))


def main():
    mods = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("VCMI_MODS")
                or Path.home() / ".var/app/eu.vcmi.VCMI/data/vcmi/Mods")
    for mod in OUT:
        if not (mods / REFORGED / "mods" / mod / "mod.json").exists():
            sys.exit(f"{mods / REFORGED / 'mods' / mod} not found: copy the directory {REFORGED} of this repository to Mods first")
    lod = next((p for p in (mods.parent / "Data").glob("*") if p.name.lower() == "h3sprite.lod"), None)
    if not lod:
        sys.exit(f"{mods.parent / 'Data'}/H3sprite.lod not found: the icons are made from the pictures of your game")
    game.LOD[0] = str(lod)
    try:
        files = sources()
    except ValueError as e:
        sys.exit(f"cannot download a picture, no icon was changed: {e}")

    def source(name):
        return Image.open(io.BytesIO(files[name])).convert("RGBA")

    pictures = {"new-skills": skills.build(source), "hero-growth": specs.build(source)}
    for mod, icons in pictures.items():
        folder = mods / REFORGED / "mods" / mod / OUT[mod]
        for name, im in icons.items():
            data = io.BytesIO()
            im.convert("RGBA").save(data, "PNG")
            write(folder / f"{name}.png", data.getvalue())
        print(f"{folder}: {len(icons)} icons")


if __name__ == "__main__":
    main()
