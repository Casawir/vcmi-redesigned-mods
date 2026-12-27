"""Put new versions of third-party mods into a Mods directory, keeping the local changes to them.

    python3 -I apply_updates.py MODS MOD_SETTINGS_JSON NAME=UNPACKED_DIR...

NAME is the mod's directory name. The old directory is replaced as a whole, so files that are hard links to another copy
of the game stay as they are there. All mods are prepared first and then replaced together; a run that fails leaves
them, polish-extra and the settings as they were. Local changes carried over:
- translation/polish-local.json files and their entry in mod.json,
- hota: the Community Expansion depends on Cove, or random maps with its Anchor Bay fail,
- tears-of-ashan: our temple of Uriel guards, taken from the old archive, and the adventure map sounds listed in
  REMOVED_SOUNDS stay removed,
- tears-of-ashan: a Polish text for the new description of the Angelic Alliance,
- highlands-town and ruins-town: the Polish name and description in each mod.json replace the new version's,
- highlands-town and ruins-town moved their content into the submod 04modern: the texts of polish-extra and the
  switches of the submods follow.
"""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

RESCOPED = ("highlands-town", "ruins-town")
EDITION = "04modern"
# old submod -> new submod; None: its texts are in the new mod or its content is gone
MOVED_SUBMODS = {
    "highlands-town/mods/gameBalance/mods/heroes": None,
    "ruins-town/mods/hota": None,
    "ruins-town/mods/legacy": "ruins-town/mods/04modern/mods/legacy",
}
SWITCHES = {
    "highlands-town": {
        "00bastille": False, "01classic": False, "02renaissance": False, "03heritage": False, "04modern": True,
        "04modern.bulwarkcompat": True, "04modern.hotagamebalance": "gamebalance.heroes"},
    "ruins-town": {
        "01ancestral": False, "02guardians": False, "03wildlands": False, "04modern": True,
        "04modern.bonusicons": "bonuses icons", "04modern.hota": "hota", "04modern.hotafirstaid": True,
        "04modern.hotagamebalance": "hotagamebalance", "04modern.hotahighlandsterrain": True,
        "04modern.legacy": "legacy", "05bonusicons": "bonuses icons"},
}
KEPT_FROM_OLD = {"tears-of-ashan/mods/toa-boss-encounters/content.zip": ["config/banks/urielBossBank.json"]}
# texts that a new version added in English only
NEW_TEXTS = {"tears-of-ashan": {
    "artifact.core.angelicAlliance.description":
        "{Miecz anielskiego sojuszu}\n\nOprócz działania swoich części pozwala łączyć w armii bez kary do morale "
        "stworzenia z miast dobrych (Zamek, Bastion, Forteca, Sanktuarium) i neutralnych (Twierdza, Cytadela, Wrota "
        "Żywiołów, Przystań, Fabryka, Warownia). Na początku bitwy rzuca też mistrzowską Modlitwę na 10 rund.",
}}
# we removed these, so the game plays its own; sounds that a new version adds stay
REMOVED_SOUNDS = {"tears-of-ashan/mods/toa-ashan-sounds/content.zip": [f"sounds/{name}.mp3" for name in (
    "BUILDTWN CHEST NEWMONTH NEWWEEK NWHEROLV PICKUP01 PICKUP02 PICKUP03 PICKUP04 PICKUP05 PICKUP06 PICKUP07 "
    "TREASURE").split()]}


def loads(text):
    """VCMI's relaxed JSON: comments and trailing commas."""
    token = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', re.S)
    text = token.sub(lambda m: m.group(1) or "", text)
    text = re.sub(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])', lambda m: m.group(1) or "", text)
    return json.loads(text, strict=False)


def read_json(path):
    return loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    """A new file, never a write into the old one: that may be a hard link."""
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    new.write_text(json.dumps(data, indent="\t", ensure_ascii=False) + "\n", encoding="utf-8")
    new.replace(path)


def rescope(key):
    """hero.highlands-town.a_daive.name -> hero.highlands-town.04modern.a_daive.name

    The texts of a mod's scripts keep the mod's own name as their scope."""
    for mod in RESCOPED:
        # by name: a hero id can start with two digits too
        editions = "|".join(name for name in SWITCHES[mod] if "." not in name)
        key = re.sub(rf"\b{mod}([.:])(?!(?:{editions})\b|script\.)", rf"{mod}.{EDITION}\1", key)
    return key


def submods(root):
    """The folder of a mod's submods."""
    return root / ("Mods" if (root / "Mods").is_dir() else "mods")


def carry_polish(old, new, name):
    # The first update of a rescoped mod moves its texts into the edition; later ones keep every file in its place.
    first = name in RESCOPED and not (submods(old) / EDITION).is_dir()
    carried = {}
    for source in sorted(old.rglob("polish-local.json")):
        sub = source.relative_to(old).parent.parent.parent  # .../Content/translation/polish-local.json
        place = f"{name}/{sub}".removesuffix("/.")
        if place in MOVED_SUBMODS:
            if MOVED_SUBMODS[place] is None:
                print(f"  not carried, the new version has its own: {place}")
                continue
            target = new.parent / MOVED_SUBMODS[place]
        elif first:
            target = submods(new) / EDITION
        else:
            target = new / sub
        if not (target / "mod.json").exists():
            sys.exit(f"{place}: no submod {target} in the new version")
        carried.setdefault(target, {}).update({rescope(k): v for k, v in read_json(source).items()})
    for target, texts in carried.items():
        if target == new:
            texts.update(NEW_TEXTS.get(name, {}))
        write_json(target / "Content/translation/polish-local.json", texts)
        info = read_json(target / "mod.json")
        files = info.setdefault("polish", {}).setdefault("translations", [])
        if "translation/polish-local.json" not in files:
            files.append("translation/polish-local.json")
        write_json(target / "mod.json", info)


def carry_names(old, new, name):
    """The Polish names and descriptions the launcher shows: ours were edited in the mod.json files."""
    if name not in RESCOPED:
        return
    for source in sorted(old.rglob("mod.json")):
        ref = source.relative_to(old)
        ours = {k: v for k, v in read_json(source).get("polish", {}).items() if k in ("name", "description")}
        if not ours:
            continue
        if not (new / ref).exists():
            print(f"  Polish name not carried, the new version has no {name}/{ref}")
            continue
        info = read_json(new / ref)
        polish = info.setdefault("polish", {})
        if any(polish.get(k) != v for k, v in ours.items()):
            polish.update(ours)
            write_json(new / ref, info)
            print(f"  our Polish name and description kept: {name}/{ref}")


def rewrite_zip(path, drop=(), replace=None):
    replace = replace or {}
    new = path.with_name(path.name + ".new")
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(new, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            if item.filename not in drop:
                dst.writestr(item, replace.get(item.filename, src.read(item)))
    new.replace(path)


def carry_archives(old, new, name):
    for ref, files in KEPT_FROM_OLD.items():
        if ref.startswith(name + "/"):
            with zipfile.ZipFile(new.parent / ref) as z:
                if missing := set(files) - set(z.namelist()):
                    sys.exit(f"{ref}: the new version has no {', '.join(sorted(missing))}, so ours would be lost")
            with zipfile.ZipFile(old.parent / ref) as z:
                rewrite_zip(new.parent / ref, replace={f: z.read(f) for f in files})
    for ref, sounds in REMOVED_SOUNDS.items():
        if ref.startswith(name + "/"):
            with zipfile.ZipFile(new.parent / ref) as z:
                missing = [f for f in sounds if f not in z.namelist()]
            print(f"  sounds left out: {len(sounds) - len(missing)}")
            if missing:
                print(f"  not in the new version (renamed?): {', '.join(missing)}")
            rewrite_zip(new.parent / ref, drop=sounds)


def prepare(mods, name, unpacked, staging):
    """The new version of a mod with our changes in it, built in `staging`."""
    old = mods / name
    versions = [read_json(p / "mod.json")["version"] for p in (old, unpacked)]
    print(f"{name}: {versions[0]} -> {versions[1]}")
    # carry_archives and MOVED_SUBMODS name files from the Mods directory, so the old one stays in place for now
    shutil.copytree(unpacked, staging / name)
    carry_polish(old, staging / name, name)
    carry_names(old, staging / name, name)
    carry_archives(old, staging / name, name)
    if name == "hota":
        path = staging / "hota/mods/supplementary/mod.json"
        info = read_json(path)
        if "hota.cove" not in [d.lower() for d in info["depends"]]:
            info["depends"].append("hota.cove")
            write_json(path, info)
            print("  hota.cove added to the depends of the Community Expansion")


def swap(mods, settings, names, staging):
    """Put the prepared mods in place, each old one aside as NAME.old, and update the files that follow them.
    On a failure everything is put back."""
    texts = [settings, mods / "polish-extra/Content/translation/polish.json", mods / "polish-extra/mod.json"]
    saved = {path: path.read_bytes() for path in texts if path.exists()}
    try:
        for name in names:
            (mods / name).rename(mods / f"{name}.old")
            (staging / name).rename(mods / name)
        update_polish_extra(mods, names)
        update_settings(settings, names)
    except BaseException:
        for name in names:
            old, aside = mods / name, mods / f"{name}.old"
            if aside.exists():
                if old.exists():
                    old.rename(staging / name)
                aside.rename(old)
        for path, data in saved.items():
            if path.read_bytes() != data:
                path.write_bytes(data)
        raise


def update_polish_extra(mods, names):
    names = [n for n in names if n in RESCOPED]
    root = mods / "polish-extra"
    if not names or not root.exists():
        return
    path = root / "Content/translation/polish.json"
    write_json(path, {rescope(k): v for k, v in read_json(path).items()})
    info = read_json(root / "mod.json")
    info["softDepends"] = sorted({d for d in info["softDepends"] if d.split(".")[0] not in names}
                                 | {n for n in names}
                                 | {f"{n}.{s}" for n in names for s in SWITCHES[n] if s.startswith(EDITION)})
    write_json(root / "mod.json", info)


def update_settings(path, names):
    data = read_json(path)
    for preset in data["presets"].values():
        for name in names:
            if name in SWITCHES and name in preset.get("settings", {}):
                old = preset["settings"][name]
                if EDITION not in old:  # else its switches already name the submods of the new layout
                    preset["settings"][name] = {
                        k: old.get(v, False) if isinstance(v, str) else v for k, v in SWITCHES[name].items()}
    write_json(path, data)


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    mods, settings = Path(sys.argv[1]), Path(sys.argv[2])
    pairs = [a.split("=", 1) for a in sys.argv[3:]]
    names = [n for n, _ in pairs]
    left = [p for n in names for p in (mods / f"{n}.new", mods / f"{n}.old") if p.exists()]
    if left:
        sys.exit(f"left from an interrupted run: {', '.join(map(str, left))}\n"
                 "Move each NAME.old back to NAME, in place of what is there, and run again.")
    staging = mods.parent / "update-staging"
    if staging.exists():
        shutil.rmtree(staging)
    for name, unpacked in pairs:
        prepare(mods, name, Path(unpacked), staging)
    swap(mods, settings, names, staging)
    # Only now, with everything done, do the old versions go; each leaves Mods whole, in one rename.
    for name in names:
        (mods / f"{name}.old").rename(staging / f"{name}.old")
    shutil.rmtree(staging)


if __name__ == "__main__":
    main()
