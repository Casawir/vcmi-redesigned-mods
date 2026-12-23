#!/usr/bin/env python3
"""Generate the VCMI mod with a second upgrade for every Factory and Bulwark creature.

Edit ALTS to change balance, then run: python3 -I gen.py
Each alternate starts as a copy of the standard upgrade (HotA stats plus the Tears of Ashan
rebalance) and keeps its cost, growth, aiValue and fightValue.
"""
import colorsys
import copy
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

MODS = Path.home() / ".var/app/eu.vcmi.VCMI/data/vcmi/Mods"
MOD_ID = "alt-factory-bulwark"
OUT = MODS / MOD_ID
PREFIX = "altfb"

SPELL_AFTER = "SPELL_AFTER_ATTACK"

# base/up: creature ids in HotA. set: stats that differ from `up`.
# drop: ability names removed from `up`. add: abilities added. en/pl: (singular, plural).
ALTS = {
    "factory": [
        dict(id="halflingSharpshooter", base="halfling", up="halflingGrenadier",
             en=("Halfling Sharpshooter", "Halfling Sharpshooters"),
             pl=("Niziołek wyborowy", "Niziołki wyborowe"),
             set=dict(hitPoints=5, attack=8, defense=3), drop=["throwingGrenade"],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"},
                  "noWallPenalty": {"type": "NO_WALL_PENALTY"}}),
        dict(id="saboteur", base="hotaMechanic", up="hotaEngineer",
             en=("Saboteur", "Saboteurs"), pl=("Sabotażysta", "Sabotażyści"),
             set=dict(attack=9, defense=4, speed=8, hitPoints=16), drop=["repair", "castLength", "spellpoints"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 30}}),
        dict(id="bastionArmadillo", base="armadillo", up="bellwetherArmadillo",
             en=("Bastion Armadillo", "Bastion Armadillos"),
             pl=("Pancernik bastionowy", "Pancerniki bastionowe"),
             set=dict(attack=5, defense=13, speed=5, damage=(4, 6)), drop=[],
             add={"extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="guardianAutomaton", base="automaton", up="sentinelAutomaton",
             en=("Guardian Automaton", "Guardian Automatons"),
             pl=("Automat strażniczy", "Automaty strażnicze"),
             set=dict(attack=12, defense=14, damage=(9, 9), hitPoints=40), drop=["firstStrike"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="duneDevourer", base="sandworm", up="olgoiKhorkhoi",
             en=("Dune Devourer", "Dune Devourers"), pl=("Pożeracz wydm", "Pożeracze wydm"),
             set=dict(attack=17, damage=(16, 20)), drop=["castsymMeditation", "castsCount"],
             add={"venom": {"type": SPELL_AFTER, "subtype": "spell.poison", "val": 30}}),
        dict(id="duelist", base="gunslinger", up="bountyHunter",
             en=("Duelist", "Duelists"), pl=("Pojedynkowicz", "Pojedynkowicze"),
             set=dict(attack=22, damage=(11, 15), hitPoints=82, defense=16), drop=["rangedRetaliation", "unlimitedRetaliation"],
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1,
                                 "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="azureCouatl", base="hotaCouatl", up="crimsonCouatl",
             en=("Azure Couatl", "Azure Couatls"), pl=("Lazurowy kuatl", "Lazurowe kuatle"),
             set=dict(speed=13, hitPoints=216, defense=19), drop=["castsymMeditation", "castsCount", "spellpower"],
             add={"spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3}}),
        dict(id="bulwarkDreadnought", base="hotaDreadnought", up="hotaJuggernaut",
             en=("Iron Colossus", "Iron Colossi"), pl=("Żelazny kolos", "Żelazne kolosy"),
             set=dict(speed=7, hitPoints=318, defense=25),
             drop=["heatStroke", "casts", "multiHexAttack", "multiHexAnimation"],
             add={"hotPlating": {"type": "FIRE_SHIELD", "val": 20},
                  "tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
    ],
    "bulwark": [
        dict(id="koboldGuard", base="kobold", up="koboldForeman",
             en=("Kobold Guard", "Kobold Guards"), pl=("Kobold strażnik", "Koboldy strażnicy"),
             set=dict(defense=8, hitPoints=10, attack=9),
             drop=["generateGold"], add={}),
        dict(id="warRam", base="mountainRam", up="argali",
             en=("War Ram", "War Rams"), pl=("Baran bojowy", "Barany bojowe"),
             set=dict(attack=9, hitPoints=19), drop=["spellDamageIncreaseAura"],
             add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="frostElf", base="snowElf", up="steelElf",
             en=("Frost Elf", "Frost Elves"), pl=("Mroźny elf", "Mroźne elfy"),
             set=dict(attack=12, defense=8, shots=12, damage=(5, 7)), drop=["noRangeBlock"],
             add={"freezingShot": {"type": SPELL_AFTER, "subtype": "freezingShot", "val": 15,
                                   "addInfo": [0, 1]}}),
        dict(id="yetiBerserker", base="yeti", up="yetiRunemaster",
             en=("Yeti Berserker", "Yeti Berserkers"), pl=("Yeti berserker", "Yeti berserkerzy"),
             set=dict(attack=13, defense=8, damage=(9, 11), hitPoints=45),
             drop=["castRuneOfCharge", "castRuneOfExorcism", "runePower", "spellpoints"],
             add={"crush": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="warShaman", base="shaman", up="greatShaman",
             en=("War Shaman", "War Shamans"), pl=("Szaman wojenny", "Szamani wojenni"),
             set=dict(), drop=["castRuneOfControl", "castRuneOfThunderclap", "freezingShot"],
             add={"castBloodlust": {"type": "SPELLCASTER", "subtype": "spell.bloodlust", "val": 2},
                  "noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="ragingMammoth", base="mammoth", up="warMammoth",
             en=("Raging Mammoth", "Raging Mammoths"),
             pl=("Rozjuszony mamut", "Rozjuszone mamuty"),
             set=dict(attack=16, defense=16, damage=(17, 23)),
             drop=["defenseBonusWhileDefending", "showTheIcon"],
             add={}),
        dict(id="glacierJotunn", base="jotunn", up="jotunnWarlord",
             en=("Glacier Jotunn", "Glacier Jotunns"),
             pl=("Jotun lodowcowy", "Jotunowie lodowcowi"),
             set=dict(speed=9, hitPoints=325, damage=(44, 54)),
             drop=["castsTeleport", "casts", "flyerReduction", "improvedWindAura"],
             add={"extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1},
                  "immuneToIceBolt": {"type": "SPELL_IMMUNITY", "subtype": "spell.iceBolt"},
                  "immuneToFrostRing": {"type": "SPELL_IMMUNITY", "subtype": "spell.frostRing"}}),
    ],
}

HORDE_LEVEL = {"factory": 3, "bulwark": 6}


def loads(data):
    """Parse VCMI's relaxed JSON: // comments and trailing commas."""
    text = data.decode("utf-8-sig")
    token = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', re.S)
    text = token.sub(lambda m: m.group(1) or "", text)
    text = re.sub(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])', lambda m: m.group(1) or "", text)
    return json.loads(text, strict=False)


class Archive:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.names = {n.lower(): n for n in self.zip.namelist()}

    def has(self, name):
        return name.lower() in self.names

    def read(self, name):
        return self.zip.read(self.names[name.lower()])


def merge(dst, src):
    """VCMI patch merge: objects merge key by key, `key#override` and other values replace."""
    for key, value in src.items():
        name, _, flag = key.partition("#")
        if flag != "override" and isinstance(value, dict) and isinstance(dst.get(name), dict):
            merge(dst[name], value)
        else:
            dst[name] = copy.deepcopy(value)


def paint(hue=None, width=20, to=None, shift=0.5, sat=(0.0, 1.0), val=(0.0, 1.0),
          s=1.0, set_s=None, v=1.0, alpha=1.0):
    """One material to repaint: which pixels (hue centre and half-width, saturation and value
    range) and how (new hue `to`, saturation factor `s` or fixed `set_s`, brightness `v`).
    `alpha` blends the new colour over the original; `shift` keeps that much of the hue spread."""
    return dict(hue=hue, width=width, to=to, shift=shift, sat=sat, val=val,
                s=s, set_s=set_s, v=v, alpha=alpha)


# Only the listed materials change; skin, wood, horns and highlights keep their colours.
PAINT = {
    # red vest -> forest green
    "halflingSharpshooter": [paint(hue=6, width=11, sat=(0.5, 1), to=115, s=0.75, v=0.92)],
    # black leather -> oxblood; hair and skin share their hues, so both stay
    "saboteur": [paint(sat=(0, 0.28), val=(0.07, 0.36), to=358, set_s=0.6, alpha=0.8)],
    # rust shell -> slate blue
    "bastionArmadillo": [paint(hue=16, width=22, sat=(0.35, 1), to=212, s=0.45, v=1.05)],
    # brass -> polished steel, orange lamp -> cyan
    "guardianAutomaton": [paint(hue=12, width=14, sat=(0.75, 1), val=(0.55, 1), to=188, s=0.9),
                          paint(hue=44, width=18, sat=(0.25, 1), to=212, s=0.22, v=1.06)],
    # violet hide -> desert ochre, pink maw -> venom green
    "duneDevourer": [paint(hue=333, width=28, sat=(0.25, 1), to=95, s=1.0),
                     paint(hue=260, width=55, sat=(0.05, 0.6), to=36, set_s=0.42, v=1.08,
                           alpha=0.85)],
    # black coat -> navy, gold -> silver, red scarf and feather -> sky blue
    "duelist": [paint(hue=356, width=14, sat=(0.45, 1), to=202, s=0.85, v=1.1),
                paint(hue=42, width=14, sat=(0.35, 1), val=(0.3, 1), to=215, s=0.18, v=1.08),
                paint(sat=(0, 0.3), val=(0.06, 0.34), to=222, set_s=0.5, alpha=0.7)],
    # crimson plumage -> azure, gold armour stays
    "azureCouatl": [paint(hue=355, width=19, sat=(0.25, 1), to=204, s=0.95, v=1.06)],
    # brass -> gunmetal
    "bulwarkDreadnought": [paint(hue=44, width=20, sat=(0.2, 1), to=218, s=0.13, v=0.74)],

    # blue skin -> moss green
    "koboldGuard": [paint(hue=213, width=26, sat=(0.22, 1), val=(0.2, 1), to=92, s=0.8, v=0.95)],
    # pale blue fleece -> chestnut
    "warRam": [paint(hue=208, width=30, sat=(0.05, 1), to=24, set_s=0.42, v=0.68, alpha=0.93)],
    # tan fur -> hoarfrost, blue shield and plume -> ice cyan
    "frostElf": [paint(hue=36, width=15, sat=(0.15, 0.75), val=(0.3, 1), to=205, s=0.22, v=1.18,
                       alpha=0.85),
                 paint(hue=213, width=28, sat=(0.3, 1), to=186, s=0.85, v=1.3)],
    # blue skin -> blood red, white fur slightly ashen
    "yetiBerserker": [paint(hue=218, width=28, sat=(0.25, 1), to=4, s=0.9, v=0.95),
                      paint(sat=(0, 0.16), val=(0.45, 1), to=25, set_s=0.1, v=0.86, alpha=0.6)],
    # black cloak -> oxblood
    "warShaman": [paint(sat=(0, 0.3), val=(0.07, 0.36), to=355, set_s=0.6, alpha=0.75)],
    # blue caparison -> war red, brown fur -> almost black
    "ragingMammoth": [paint(hue=212, width=28, sat=(0.25, 1), to=2, s=0.95),
                      paint(hue=24, width=17, sat=(0.3, 1), val=(0, 0.75), s=0.45, v=0.66)],
    # bronze -> frosted steel
    "glacierJotunn": [paint(hue=28, width=19, sat=(0.22, 1), to=208, s=0.42, v=1.05,
                            alpha=0.92)],
}


def ramp(x, lo, hi, feather):
    """1 inside [lo, hi], falling linearly to 0 over `feather` outside it."""
    outside = max(lo - x, x - hi, 0.0)
    return max(0.0, 1.0 - outside / feather)


def luma(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def repaint(r, g, b, materials):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    best, weight, offset = None, 0.0, 0.0
    for m in materials:
        w = ramp(s, *m["sat"], 0.07) * ramp(v, *m["val"], 0.08)
        delta = 0.0
        if m["hue"] is not None:
            delta = (h * 360 - m["hue"] + 180) % 360 - 180
            w *= ramp(abs(delta), 0, m["width"], 12)
        if w > weight:
            best, weight, offset = m, w, delta
    if best is None or v < 0.05:
        return r, g, b
    new_h = h if best["to"] is None else ((best["to"] + offset * best["shift"]) / 360) % 1.0
    new_s = min(1.0, s * best["s"]) if best["set_s"] is None else best["set_s"]
    rgb = [c * 255 for c in colorsys.hsv_to_rgb(new_h, new_s, v)]
    # Keep the original shading: match the old brightness, scaled by the material's factor.
    scale = luma(r, g, b) * best["v"] / max(luma(*rgb), 1.0)
    mix = weight * best["alpha"]
    return tuple(min(255, round(old * (1 - mix) + new * scale * mix))
                 for old, new in zip((r, g, b), rgb))


def recolor_def(data, materials):
    """A DEF stores one 256-colour palette at offset 16; entries 0-7 mean transparency,
    shadow and selection outline, so they stay as they are."""
    out = bytearray(data)
    for i in range(8, 256):
        off = 16 + 3 * i
        out[off:off + 3] = bytes(repaint(*out[off:off + 3], materials))
    return bytes(out)


def save_png(image):
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


def recolor_frame(data, materials):
    image = Image.open(io.BytesIO(data))
    if image.mode == "P":
        # Battle frames use the DEF palette layout, so entries 0-7 stay as they are.
        palette = image.getpalette()
        for off in range(3 * 8, len(palette), 3):
            palette[off:off + 3] = repaint(*palette[off:off + 3], materials)
        image.putpalette(palette)
        return save_png(image)
    image = image.convert("RGBA")
    image.putdata([(*repaint(r, g, b, materials), a) if a else (r, g, b, a)
                   for r, g, b, a in image.getdata()])
    return save_png(image)


def portrait_background(archive, faction, folder):
    """The scenery behind a town's portraits is the same picture in every one of them, so the
    per-pixel median over all of the town's portraits is that scenery without any creature."""
    images = [Image.open(io.BytesIO(archive.read(n))).convert("RGB")
              for n in archive.names
              if f"hota/{faction}/creatures/{folder.lower()}/" in n and n.endswith(".png")]
    size = max((i.size for i in images), key=[i.size for i in images].count)
    columns = zip(*(list(i.getdata()) for i in images if i.size == size))
    out = Image.new("RGB", size)
    out.putdata([tuple(sorted(c)[len(c) // 2] for c in zip(*pixel)) for pixel in columns])
    return out


def recolor_icon(data, materials, background):
    """Repaint the creature on a portrait and leave the town scenery alone."""
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    figure = Image.new("L", image.size, 255)
    if background.size == image.size:
        diff = ImageChops.difference(image.convert("RGB"), background)
        figure.putdata([255 if max(p) > 22 else 0 for p in diff.getdata()])
        figure = figure.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    painted = image.copy()
    painted.putdata([(*repaint(r, g, b, materials), a) for r, g, b, a in image.getdata()])
    return save_png(Image.composite(painted, image, figure))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json(path, obj):
    write(path, json.dumps(obj, indent="\t", ensure_ascii=False).encode())


def recolor_asset(archive, ref, alt_id, faction):
    """Copy the sprite(s) behind `ref` under a new name, repainted. Returns the new ref."""
    materials = PAINT[alt_id]
    stem = re.sub(r"\.(def|png|json)$", "", ref, flags=re.I)
    ext = ref[len(stem):]
    # Keep the folder name: Bulwark's small and large portraits share their file names.
    folder, name = stem.split("/")[-2:]
    new_stem = f"{PREFIX}/{alt_id}/{folder}/{name}"
    found = False
    for root in ("sprites", "data"):
        if archive.has(f"{root}/{stem}.def"):
            write(OUT / f"content/{root}/{new_stem}.def",
                  recolor_def(archive.read(f"{root}/{stem}.def"), materials))
            found = True
        if archive.has(f"{root}/{stem}.png"):
            data = archive.read(f"{root}/{stem}.png")
            if folder.lower().startswith("icons"):
                data = recolor_icon(data, materials,
                                    portrait_background(archive, faction, folder))
            else:
                data = recolor_frame(data, materials)
            write(OUT / f"content/{root}/{new_stem}.png", data)
            found = True
        if archive.has(f"{root}/{stem}.json"):
            anim = loads(archive.read(f"{root}/{stem}.json"))
            base = anim.get("basepath", "")
            for frame in anim.get("images", []):
                source = f"{root}/{base}{frame['file']}"
                if not archive.has(source):
                    source = f"data/{base}{frame['file']}"
                png = archive.read(source)
                if "overlay" not in frame["file"].lower():
                    png = recolor_frame(png, materials)
                write(OUT / f"content/{root}/{new_stem}/{frame['file']}", png)
            anim["basepath"] = f"{new_stem}/"
            write_json(OUT / f"content/{root}/{new_stem}.json", anim)
            found = True
    if not found:
        sys.exit(f"sprite not found: {ref}")
    return new_stem + ext


def find_structure(archive, faction, key):
    for name in archive.names:
        if name.startswith(f"config/hota/{faction}/") and name.endswith(".json"):
            stack = [loads(archive.read(name))]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    hit = node.get(key)
                    if isinstance(hit, dict) and "x" in hit:
                        return hit
                    stack.extend(node.values())
    sys.exit(f"structure not found: {faction} {key}")


def polish_strings():
    strings = {}
    for path in [*MODS.glob("hota/**/content.zip"), MODS / "tears-of-ashan/content.zip"]:
        archive = Archive(path)
        for name in archive.names:
            if name.endswith("polish.json"):
                strings.update(loads(archive.read(name)))
    return strings


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    toa = Archive(MODS / "tears-of-ashan/content.zip")
    polish_in = polish_strings()
    polish = {}
    creature_files, faction_files = [], []

    for faction, alts in ALTS.items():
        hota = Archive(MODS / f"hota/mods/{faction}/content.zip")
        rebalance = loads(toa.read(f"config/creatures/{faction}/rebalance.json"))
        creatures, links, town_creatures, structures, buildings = {}, {}, [], {}, {}

        for level, alt in enumerate(alts, start=1):
            src = loads(hota.read(f"config/hota/{faction}/creatures/{alt['up']}.json"))[alt["up"]]
            unit = copy.deepcopy(src)
            merge(unit, rebalance.get(f"hota.{faction}:{alt['up']}", {}))
            unit.pop("index", None)
            unit["name"] = {"singular": alt["en"][0], "plural": alt["en"][1]}
            unit["upgrades"] = [f"hota.{faction}:{alt['up']}"]
            for stat, value in alt["set"].items():
                unit[stat] = {"min": value[0], "max": value[1]} if stat == "damage" else value

            abilities = unit.setdefault("abilities", {})
            unknown = [name for name in alt["drop"] if name not in abilities]
            if unknown:
                sys.exit(f"{alt['id']}: {alt['up']} has no ability {unknown}")
            for name in alt["drop"]:
                del abilities[name]
            for name, ability in abilities.items():
                # Limiters and army counters name the creature they belong to.
                text = json.dumps(ability).replace(f'"{alt["up"]}"', f'"{alt["id"]}"')
                abilities[name] = json.loads(text)
                for owner in (f"hota.{faction}.{alt['up']}", f"tears-of-ashan.{alt['up']}"):
                    translated = polish_in.get(f"creatures.{owner}.bonus.{name}")
                    if translated:
                        polish[f"creatures.{MOD_ID}.{alt['id']}.bonus.{name}"] = translated
            abilities.update(copy.deepcopy(alt["add"]))

            graphics = unit["graphics"]
            for key in ("animation", "map", "iconSmall", "iconLarge",
                        "mapAttackFromRight", "mapAttackFromLeft"):
                if key in graphics:
                    graphics[key] = recolor_asset(hota, graphics[key], alt["id"], faction)
            creatures[alt["id"]] = unit

            base = "core:halfling" if alt["base"] == "halfling" else f"hota.{faction}:{alt['base']}"
            links[base] = {"upgrades": [alt["up"], alt["id"]]}
            links[f"hota.{faction}:{alt['up']}"] = {"upgrades": [alt["id"]]}
            town_creatures.append([alt["base"], alt["up"], alt["id"]])

            old = find_structure(hota, faction, f"dwellingUpLvl{level}")
            structure = {k: old[k] for k in ("x", "y", "z", "border") if k in old}
            structure.update(animation="town-screen/cyan", area="town-screen/cyan")
            structures[f"dwellingUp2Lvl{level}"] = structure
            buildings[f"dwellingUp2Lvl{level}"] = {
                "name": f"Alt. {alt['en'][0]} dwelling",
                "description": f"Allows you to recruit {alt['en'][1]}.",
                "mode": "auto",
                "requires": ["allOf", [f"dwellingUpLvl{level}"]],
            }
            key = f"building.{MOD_ID}.{faction}.dwellingUp2Lvl{level}"
            polish[f"{key}.name"] = f"Siedlisko: {alt['pl'][1]}"
            polish[f"{key}.description"] = f"Pozwala rekrutować: {alt['pl'][1]}."
            polish[f"creatures.{MOD_ID}.{alt['id']}.name.singular"] = alt["pl"][0]
            polish[f"creatures.{MOD_ID}.{alt['id']}.name.plural"] = alt["pl"][1]

        horde = HORDE_LEVEL[faction]
        old = find_structure(hota, faction, "horde1Upgr")
        structure = {k: old[k] for k in ("x", "y", "z", "border") if k in old}
        structure.update(animation="town-screen/cyan", area="town-screen/cyan",
                         hidden=True, builds="horde1Upgr")
        structures["horde1Upgr2"] = structure
        buildings["horde1Upgr2"] = {
            "name": "Horde dwelling",
            "description": f"Increases {alts[horde - 1]['en'][1]} production.",
            "mode": "auto",
            "requires": ["allOf", ["horde1Upgr"]],
        }
        polish[f"building.{MOD_ID}.{faction}.horde1Upgr2.name"] = "Hodowla"
        polish[f"building.{MOD_ID}.{faction}.horde1Upgr2.description"] = (
            f"Zwiększa przyrost: {alts[horde - 1]['pl'][1]}.")

        creatures.update(links)
        write_json(OUT / f"content/config/{faction}-creatures.json", creatures)
        write_json(OUT / f"content/config/{faction}-town.json", {
            f"hota.{faction}:{faction}": {"town": {
                "creatures": town_creatures,
                "structures": structures,
                "buildings": buildings,
            }}})
        creature_files.append(f"config/{faction}-creatures.json")
        faction_files.append(f"config/{faction}-town.json")

    write_json(OUT / "content/translation/polish.json", polish)
    write_json(OUT / "mod.json", {
        "name": "Factory and Bulwark alternate upgrades",
        "description": "A second upgrade for every Factory and Bulwark creature (recoloured).",
        "author": "local",
        "version": "1.0.0",
        "modType": "Creatures",
        "compatibility": {"min": "1.7.3"},
        # hota: pirate projectile; vcmi-extras icons and wasteland: the Tears of Ashan
        # wasteland movement ability copied from the Factory creatures.
        "depends": ["tears-of-ashan", "hota", "hota.factory", "hota.bulwark",
                    "hota.wastelandterrain", "vcmi-extras.bonusicons.bonus icons"],
        "creatures": creature_files,
        "factions": faction_files,
        "polish": {
            "name": "Alternatywne ulepszenia Fabryki i Warowni",
            "description": "Drugie ulepszenie każdej jednostki Fabryki i Warowni (przekolorowane).",
            "translations": ["translation/polish.json"],
        },
    })
    print(f"wrote {OUT}: {sum(len(a) for a in ALTS.values())} creatures, "
          f"{len(polish)} Polish strings")


if __name__ == "__main__":
    main()
