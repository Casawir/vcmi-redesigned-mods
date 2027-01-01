#!/usr/bin/env python3
"""Compare whole towns: a week's army (with horde buildings and an average level-10 hero) against
every other town's, set against what the army and its dwellings cost.

    python3 -I towns.py
"""
import copy
import math
import re
import struct
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import balance as b
import gen

HERE = Path(__file__).resolve().parent
GOLD_VALUE = dict(wood=250, ore=250, mercury=500, sulfur=500, crystal=500, gems=500, gold=1)
HOTA_TOWNS = ("cove", "factory", "bulwark")
# Their buildings and heroes come from a mod's JSON.
MOD_TOWNS = HOTA_TOWNS + ("asylum",) + tuple(gen.MOD_TOWNS)
HERO_LEVEL_UPS_LOW, HERO_LEVEL_UPS_HIGH = 8, 1  # a level-10 hero
NECROMANCY = 0.15  # expert, with HotA's skill balance
CAMPAIGN_WEEKS = 4


def gold_value(cost):
    return sum(GOLD_VALUE.get(k, 0) * (v or 0) for k, v in cost.items())


def lod_table(wanted):
    lod = (b.VCMI / "Data/H3bitmap.lod").read_bytes()
    for i in range(struct.unpack_from("<I", lod, 8)[0]):
        name, off, size, _, packed = struct.unpack_from("<16s4I", lod, 92 + 32 * i)
        if name.split(b"\0")[0].lower() == wanted:
            raw = zlib.decompress(lod[off:off + packed]) if packed else lod[off:off + size]
            return [r.split("\t") for r in raw.decode("cp1250").split("\r\n")]
    sys.exit(f"{wanted} not found")


def town_json(town, key):
    """Merged `town` block of a faction: base game, HotA or a town mod, then HotA balance, then
    Ashan, then new-towns-balance."""
    merged = {}
    if town in HOTA_TOWNS:
        archive = gen.Archive(gen.MODS / f"hota/mods/{town}/content.zip")
        for name in archive.names:
            if name.startswith(f"config/hota/{town}/town/") and name.endswith(".json"):
                for block in gen.loads(archive.read(name)).values():
                    if isinstance(block, dict):
                        gen.merge(merged, block.get("town", {}))
    elif town == "asylum":
        data = gen.loads(gen.town_archive(town).read("config/asylum/town.json"))
        gen.merge(merged, data[town]["town"])
    elif town in gen.MOD_TOWNS:
        gen.merge(merged, gen.mod_source(town)["town"])
    else:
        data = gen.loads((HERE / f"core-factions/{town}.json").read_bytes())
        gen.merge(merged, data[town]["town"])
    patches = [(gen.Archive(gen.MODS / "hota/mods/gameBalance/mods/factions/content.zip"),
                "config/hotaGameBalance/factions.json"),
               (gen.Archive(gen.MODS / "tears-of-ashan/content.zip"), f"config/town-screen/{town}.json"),
               (gen.Folder(HERE / gen.SUBMODS / "new-towns-balance/content"), "config/factions.json"),
               (gen.Folder(HERE / gen.SUBMODS / "atlantis/content"), "config/factions.json")]
    for archive, name in patches:
        if archive.has(name):
            for faction, block in gen.loads(archive.read(name)).items():
                if faction.split(":")[-1] == town:
                    gen.merge(merged, block.get("town", {}))
    return merged.get(key)


def dwelling_cost(town, levels):
    """Gold value of every dwelling and its upgrade."""
    costs = {}
    if town not in MOD_TOWNS:
        rows = lod_table(b"building.txt")
        start = next(i for i, r in enumerate(rows) if r[0] == "Dwellings")
        at = next(i for i in range(start, len(rows)) if rows[i][0].lower() == town)
        for n, row in enumerate(rows[at + 1:at + 15]):
            name = f"dwellingLvl{n + 1}" if n < 7 else f"dwellingUpLvl{n - 6}"
            costs[name] = {k: int(x) for k, x in zip(b.RESOURCES, row[:7])}
    for name, building in (town_json(town, "buildings") or {}).items():
        if re.fullmatch(r"dwelling(Up)?Lvl\d", name) and building.get("cost"):
            costs.setdefault(name, {})
            gen.merge(costs[name], building["cost"])
    missing = [n for n in range(1, levels + 1) if f"dwellingUpLvl{n}" not in costs]
    if missing:
        sys.exit(f"{town}: no dwelling cost for levels {missing}")
    return sum(map(gold_value, costs.values()))


def heroes(town):
    """Attack and defense of a level-10 hero, averaged over the town's two classes."""
    changes = gen.loads(gen.Archive(gen.MODS / "tears-of-ashan/content.zip")
                        .read("config/classes/classChanges.json"))
    if town in HOTA_TOWNS:
        archive = gen.Archive(gen.MODS / f"hota/mods/{town}/content.zip")
        classes = {k: v for n in archive.names
                   if n.startswith(f"config/hota/{town}/heroclasses/") and n.endswith(".json")
                   # "core:knight" and the like are changes to another mod's class
                   for k, v in gen.loads(archive.read(n)).items() if ":" not in k}
    elif town == "asylum":
        archive = gen.town_archive(town)
        classes = {k: v for n in ("pathfinder", "mentalist")
                   for k, v in gen.loads(archive.read(f"config/asylum/classes/{n}.json")).items()}
    elif town in gen.MOD_TOWNS:
        source = gen.mod_source(town)
        classes = {k: v for ref in source["info"]["heroClasses"]
                   for k, v in source["read"](ref).items()}
    else:
        table = [r for r in lod_table(b"hctraits.txt")[2:] if r[0]]
        order = gen.loads((HERE / "core-heroclasses.json").read_bytes())
        classes = {}
        for name, info in order.items():
            if info["faction"] == town:
                r = table[info["index"]]
                classes[name] = dict(
                    primarySkills=dict(attack=int(r[2]), defence=int(r[3])),
                    lowLevelChance=dict(attack=int(r[6]), defence=int(r[7])),
                    highLevelChance=dict(attack=int(r[10]), defence=int(r[11])))
    totals = [0.0, 0.0]
    for name, info in classes.items():
        patch = changes.get(f"core:{name}", changes.get(name))
        if patch:
            gen.merge(info, patch)
        for i, stat in enumerate(("attack", "defence")):
            totals[i] += (info["primarySkills"][stat]
                          + HERO_LEVEL_UPS_LOW * info["lowLevelChance"][stat] / 100
                          + HERO_LEVEL_UPS_HIGH * info["highLevelChance"][stat] / 100)
    return [t / len(classes) for t in totals]


def expected(a, d):
    """Share of the target's weekly value that one attack would remove, for choosing targets."""
    saved = dict(a.__dict__), dict(d.__dict__)
    dealt = b.hit(a, d, a.shots > 0)
    a.__dict__.update(saved[0])
    d.__dict__.update(saved[1])
    return dealt / d.full * d.worth


def battle(mine, theirs, scale, mine_first):
    """Whole armies on one line: each side starts on its own end, the fastest stack moves first
    and picks the target it hurts most. Returns my remaining share minus theirs."""
    sides = []
    for army, position, factor in ((mine, 0, scale), (theirs, b.START_GAP, 1.0)):
        stacks = []
        for unit, count, worth in army:
            stack = b.Stack(unit, count * factor, position)
            stack.worth = worth
            stacks.append(stack)
        sides.append(stacks)
    first, second = sides
    everyone = [(x, second) for x in first] + [(x, first) for x in second]
    everyone.sort(key=lambda p: (-p[0].unit["speed"], (p[1] is first) == mine_first))
    for _ in range(30):
        for x, _enemies in everyone:
            x.retaliations = 0
        for x, enemies in everyone:
            alive = [e for e in enemies if e.pool > 0]
            if x.pool <= 0 or not alive:
                continue
            blockers = [e for e in alive if abs(e.position - x.position) <= 1]
            if x.shots > 0:
                options = blockers if blockers and not x.has("FREE_SHOOTING") else alive
            else:
                options = [e for e in alive
                           if abs(e.position - x.position) - 1 <= x.unit["speed"]] or alive
            b.act(x, max(options, key=lambda e: expected(x, e)))
        if not any(x.pool > 0 for x in first) or not any(x.pool > 0 for x in second):
            break

    def share(stacks):
        return (sum(max(x.pool, 0) / x.full * x.worth for x in stacks)
                / sum(x.worth for x in stacks))

    return share(first) - share(second)


def army_to_draw(mine, theirs):
    lo, hi = -3.0, 3.0
    for _ in range(12):
        mid = (lo + hi) / 2
        score = battle(mine, theirs, 2 ** mid, True) + battle(mine, theirs, 2 ** mid, False)
        lo, hi = (mid, hi) if score < 0 else (lo, mid)
    return 2 ** hi


class Town:
    def __init__(self, model, name, options):
        def strength(cid):
            values = model.strengths(model.units[cid])
            return math.exp(sum(map(math.log, values)) / len(values))

        self.name = name
        gains = [math.log(max(map(strength, ids)) / strength(std)) for std, ids in options.items()]
        self.gain = math.exp(sum(gains) / len(gains)) - 1
        self.picks = {"standard": list(options),
                      "best": [max(ids, key=strength) for ids in options.values()]}
        hordes = [h for h in town_json(name, "horde") if h >= 0]
        self.counts, self.weekly = [], 0
        for level, std in enumerate(options):
            unit = model.units[std]
            # Factory's eighth line is its second level-7 creature.
            horde = unit.get("horde", 0) if level in hordes else 0
            self.counts.append(unit["growth"] + horde)
            self.weekly += self.counts[-1] * gold_value(unit["cost"])
        self.hero = heroes(name)
        self.build = dwelling_cost(name, len(options)) + 1000 * len(hordes)

    def army(self, model, line, skeletons=0.0):
        stacks = list(zip(self.picks[line], self.counts))
        if skeletons:
            stacks.append(("skeleton", skeletons))
        army = []
        for cid, count in stacks:
            unit = copy.deepcopy(model.units[cid])
            unit["attack"] += self.hero[0]
            unit["defense"] += self.hero[1]
            army.append((unit, count * b.utility(unit), unit["aiValue"] * count))
        return army


def options_by_town(model):
    extra = {}
    for std, alt in b.toa_pairs(model.units):
        extra.setdefault(std, []).append(alt)
    for alts in gen.ALTS.values():
        for a in alts:
            extra.setdefault(a["up"], []).append(a["id"])
    # Cove's Corsair upgrades once more into the Sea Dog: that is a choice, not an eighth level.
    further = {}
    for cid in model.opponents:
        for up in model.units[cid].get("upgrades", []):
            if up.split(":")[-1] in model.opponents:
                further[up.split(":")[-1]] = cid
    for child, parent in further.items():
        extra.setdefault(parent, []).append(child)
    lines = {}
    for cid in model.opponents:
        if cid not in further:
            lines.setdefault(model.units[cid]["faction"], []).append(cid)
    for faction, alts in gen.ALTS.items():
        if faction not in gen.MOD_TOWNS:
            lines[faction] = [a["up"] for a in alts]
            continue
        # The whole line-up, with the levels that have no alternate of ours.
        lines[faction] = []
        for line in gen.mod_source(faction)["town"]["creatures"]:
            ids = [ref.split(":")[-1] for ref in line]
            lines[faction].append(ids[1])
            extra.setdefault(ids[1], []).extend(ids[2:])
    return {town: {std: [std] + extra.get(std, []) for std in line} for town, line in lines.items()}


def powers(model, towns, line, necro_weeks):
    """Geometric mean of how little of a town's army draws with each other town's."""
    logs = {t.name: [] for t in towns}
    mean_count = sum(sum(t.counts) for t in towns) / len(towns)

    def army(town):
        raised = NECROMANCY * necro_weeks * mean_count if town.name == "necropolis" else 0
        return town.army(model, line, raised)

    for i, x in enumerate(towns):
        for y in towns[i + 1:]:
            k = army_to_draw(army(x), army(y))
            logs[x.name].append(-math.log(k))
            logs[y.name].append(math.log(k))
    return {n: math.exp(sum(v) / len(v)) for n, v in logs.items()}


def relative(values):
    mean = math.exp(sum(map(math.log, values.values())) / len(values))
    return {k: v / mean for k, v in values.items()}


def main():
    model = b.Model()
    towns = [Town(model, n, o) for n, o in sorted(options_by_town(model).items())]
    power = relative(powers(model, towns, "standard", 1.0))
    best = relative(powers(model, towns, "best", 1.0))
    weekly = relative({t.name: power[t.name] / t.weekly for t in towns})
    month = relative({t.name: power[t.name] / (t.build + CAMPAIGN_WEEKS * t.weekly)
                      for t in towns})
    month_best = relative({t.name: best[t.name] / (t.build + CAMPAIGN_WEEKS * t.weekly)
                           for t in towns})
    print(f"1.00 = average of {len(towns)} towns; costs in thousands of gold, resources included")
    print(f"{'town':11}{'army':>6}{'best':>6}{'week':>7}{'dwell':>7}{'per week':>9}"
          f"{'month':>7}{'month best':>11}  hero A/D  gain per level")
    for t in sorted(towns, key=lambda t: -month[t.name]):
        n = t.name
        print(f"{n:11}{power[n]:6.2f}{best[n]:6.2f}{t.weekly / 1000:7.1f}{t.build / 1000:7.1f}"
              f"{weekly[n]:9.2f}{month[n]:7.2f}{month_best[n]:11.2f}"
              f"  {t.hero[0]:.1f}/{t.hero[1]:.1f}{t.gain:12.1%}")
    print("\nnecropolis army (1.00 = average) by how much it kills per week, in town-weeks:")
    for weeks in (0.0, 0.5, 1.0, 2.0, 4.0):
        print(f"  {weeks:>3}: {relative(powers(model, towns, 'standard', weeks))['necropolis']:.2f}")


if __name__ == "__main__":
    main()
