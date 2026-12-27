#!/usr/bin/env python3
"""Compare every alternate upgrade with the standard one in a simple model of H3 combat.

    python3 -I balance.py          report
    python3 -I balance.py --tune   also search for stat changes that bring outliers into band

Strength is how few of a unit are needed to draw against one week's growth of an opponent from
another town at the same level. Abilities the model cannot simulate get a fixed factor (UTILITY).
"""
import copy
import math
import sys
import zlib
import struct
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen

VCMI = gen.MODS.parent
HERE = Path(__file__).resolve().parent
CORE_JSON = HERE / "core-creatures"  # copy of VCMI config/creatures
# games are played with weaker-attack: what an attack above the defence adds comes from that mod
COMBAT = gen.loads((HERE / gen.SUBMODS / "weaker-attack/mod.json").read_bytes())["settings"]["combat"]
CORE_TOWNS = "castle rampart tower inferno necropolis dungeon stronghold fortress conflux".split()
# Picking the better upgrade should pay about 5% per level, as with Tears of Ashan's own
# alternates. These are meant to beat the standard upgrade; the rest are meant to equal it.
BOOSTED = {"halflingSharpshooter": 1.10, "bastionArmadillo": 1.10, "duneDevourer": 1.10,
           "duelist": 1.10, "koboldGuard": 1.09, "frostElf": 1.09, "yetiBerserker": 1.09,
           "ragingMammoth": 1.09,
           "nightWarden": 1.09, "venomDancer": 1.09, "rendingHunter": 1.09, "soulEater": 1.09,
           "razorOrnia": 1.09, "bulwarkCrab": 1.09, "lanceSeahorse": 1.09, "bloodOctopus": 1.09,
           # Six alternates on seven levels (Courtyard, Forge): three of them, a little higher.
           "heartPiercer": 1.10, "flameSalamander": 1.10, "duskJabberwock": 1.10,
           "gnomeSlinger": 1.09, "packWolf": 1.09, "hunterMantis": 1.09, "emeraldDragon": 1.09,
           "forgeSniper": 1.10, "siegeBombardier": 1.10, "assaultKnight": 1.10,
           "runeAxeman": 1.10, "whaler": 1.10, "nightFalcon": 1.10, "arenaChampion": 1.10,
           "tribalWarrior": 1.10, "venomCockatrice": 1.10, "ravenousWendigo": 1.10,
           "flagellant": 1.09, "tormentor": 1.09, "hereticHunter": 1.09,
           "threeHeadedChimera": 1.09}
BAND = 0.04  # how far from its target a unit may sit before the report flags it
RESOURCES = "wood mercury ore sulfur crystal gems gold".split()
SLACK = 0.015  # the tuning loop leaves units this close to their target alone
START_GAP = 14

# Judgement calls for abilities that need allies, several targets or the adventure map.
UTILITY = {
    "throwingGrenade": 1.20,  # hits neighbouring stacks too
    "heatStroke": 1.15,
    "twoHexAttackBreath": 1.08,
    "spellImmunity": 1.10,  # immune to level 1-3 spells
    "spellDamageIncreaseAura": 1.08,
    "castsTeleport": 1.08,
    "summonLarva": 1.08,
    "castBloodlust": 1.08,
    "castsymMeditation": 1.05,
    "castDetonation": 1.05,
    "repair": 1.05,
    "castRuneOfControl": 1.06,
    "castRuneOfThunderclap": 1.06,
    "castRuneOfCharge": 1.05,
    "castRuneOfExorcism": 1.05,
    "flyerReduction": 1.04,
    "generateGold": 1.15,  # koboldForeman pays for itself on the adventure map
    "noWallPenalty": 1.03,
    "immuneToIceBolt": 1.01,
    "immuneToFrostRing": 1.01,
}

# By faction, matched by ability name or spell: other towns use the same names for other things
# (the Archangel's "resurrects", for one).
FACTION_UTILITY = {
    "asylum": {
        "spell.sorrow": 1.04,  # lowers the target's morale
        "resurrects": 1.08,  # the Shadowmare raises Apparitions once per battle
    },
    "abyss": {
        "binds": 1.04,  # the target cannot move away
        "misfortune": 1.03,
        "regeneration": 1.04,
    },
    "courtyard": {
        "fearful": 1.07,  # living enemies freeze one turn in ten
        "increasedSpellDamage": 1.05,  # the hero's spells
        "reviveVines": 1.05,
    },
    "preserve": {
        "wolfbonus": 1.03,  # helps the Dire Wolves of the same army
        "tigerBonus": 1.03,  # helps the White Tigers of the same army
        "enchanted": 1.02,
    },
    "forge": {
        "slayer": 1.02,
        "special": 1.04,  # its spell also slows the target
    },
    "highlands": {
        "castsBless": 1.06,  # blesses the whole army
        "thunderOnAttack": 1.04,  # ice bolt one attack in five
        "castLiquidFlame": 1.08,  # leaves burning hexes behind
    },
    "ruins": {
        "petrify": 1.08,  # the target may lose its turn
        "slow": 1.05,  # grapples and halves the speed
        "trapper": 1.05,  # land mines before the battle
        "wallCrasher": 1.06,  # walls only, at the start of a siege and after each attack
    },
    "cathedralTOA": {
        "hatesDemonic": 1.04,  # Inferno is one opponent in ten
        "hatesUndead": 1.04,
        "castsBlind": 1.06,  # weakness and slow are simulated, these are not
        "castsConfusion": 1.02,
        "castsCurse": 1.02,
        "castsDisruptingRay": 1.02,
        "castsMisfortune": 1.01,
        "castsSorrow": 1.01,
    },
}

# The same judgement calls by bonus type, for other towns whose ability names differ.
UTILITY_BY_TYPE = {
    "SPELL_LIKE_ATTACK": 1.20,
    "ATTACKS_ALL_ADJACENT": 1.12,
    "TWO_HEX_ATTACK_BREATH": 1.08,
    "THREE_HEADED_ATTACK": 1.08,
    "PRISM_HEX_ATTACK_BREATH": 1.10,
    "REBIRTH": 1.10,
    "DEATH_STARE": 1.08,
    "SPELLCASTER": 1.06,
}


def core_stats():
    lod = (VCMI / "Data/H3bitmap.lod").read_bytes()
    for i in range(struct.unpack_from("<I", lod, 8)[0]):
        name, off, size, _, packed = struct.unpack_from("<16s4I", lod, 92 + 32 * i)
        if name.split(b"\0")[0].lower() == b"crtraits.txt":
            raw = zlib.decompress(lod[off:off + packed]) if packed else lod[off:off + size]
            rows = [r.split("\t") for r in raw.decode("cp1250").split("\r\n")[2:]]
            return [r for r in rows if r[0].strip()]
    sys.exit("crtraits.txt not found")


def rebalance_for(toa, town):
    name = f"config/creatures/{town}/rebalance.json"
    return gen.loads(toa.read(name)) if toa.has(name) else {}


def patched(unit, patches, *keys):
    for key in keys:
        if key in patches:
            gen.merge(unit, patches[key])
    return unit


def load_units():
    """Return {id: unit} and the list of opponents: upgraded creatures of the other towns."""
    gen.check_mods(f"{gen.REFORGED}.{output['id']}" for output in gen.OUTPUTS)
    toa = gen.Archive(gen.MODS / "tears-of-ashan/content.zip")
    rows, units, opponents = core_stats(), {}, []
    balance_mod = gen.Archive(gen.MODS / "hota/mods/gameBalance/mods/creatures/content.zip")
    hota_patch = gen.loads(balance_mod.read("config/hotaGameBalance/creatures.json"))
    for town in CORE_TOWNS:
        data = gen.loads((CORE_JSON / f"{town}.json").read_bytes())
        patches = rebalance_for(toa, town)
        upgraded = {u for v in data.values() for u in v.get("upgrades", [])}
        for cid, v in data.items():
            r = rows[v["index"]]
            unit = dict(v, faction=town, hitPoints=int(r[13]), speed=int(r[14]),
                        attack=int(r[15]), defense=int(r[16]), shots=int(r[19]),
                        damage={"min": int(r[17]), "max": int(r[18])},
                        growth=int(r[11]), aiValue=int(r[10]), horde=int(r[12] or 0),
                        cost={k: int(x) for k, x in zip(RESOURCES, r[2:9]) if int(x)})
            units[cid] = patched(patched(unit, hota_patch, f"core:{cid}"), patches, cid,
                                 f"core:{cid}")
            if cid in upgraded:
                opponents.append(cid)
    # The Factory's first creature is the base game's neutral halfling.
    v = gen.loads((CORE_JSON / "neutral.json").read_bytes())["halfling"]
    r = rows[v["index"]]
    units["halfling"] = dict(v, hitPoints=int(r[13]), speed=int(r[14]), attack=int(r[15]),
                             defense=int(r[16]), damage={"min": int(r[17]), "max": int(r[18])})
    for town in ("cove", "factory", "bulwark"):
        archive = gen.Archive(gen.MODS / f"hota/mods/{town}/content.zip")
        patches = rebalance_for(toa, town)
        found = {}
        for name in archive.names:
            if name.startswith(f"config/hota/{town}/creatures/") and name.endswith(".json"):
                for cid, v in gen.loads(archive.read(name)).items():
                    if isinstance(v, dict) and "hitPoints" in v:
                        found[cid] = patched(v, patches, cid, f"hota.{town}:{cid}")
        upgraded = {u for v in found.values() for u in v.get("upgrades", [])}
        units.update(found)
        if town == "cove":
            opponents += [c for c in found if c in upgraded]
    asylum = gen.town_archive("asylum")
    for name in asylum.names:
        if name.startswith("config/asylum/creatures/") and name.endswith(".json"):
            for cid, v in gen.loads(asylum.read(name)).items():
                if v.get("faction") == "asylum":
                    units[cid] = v
    for faction in gen.MOD_TOWNS:
        source = gen.mod_source(faction)
        for line in source["town"]["creatures"]:
            for ref in line:
                cid = ref.split(":")[-1]
                if cid in units:
                    sys.exit(f"{faction}: creature id {cid} is already taken")
                units[cid] = dict(source["creatures"][cid], faction=faction)
    # games are played with new-towns-balance, whose creature changes come after the towns' own
    ours = gen.loads((HERE / gen.SUBMODS / "new-towns-balance/content/config/creatures.json").read_bytes())
    for key, patch in ours.items():
        gen.merge(units[key.split(":")[-1]], patch)
    for faction in gen.ALTS:
        out = gen.MODS / gen.SUBMODS / gen.output_of(faction)["id"]
        alts = gen.loads((out / f"content/config/{faction}-creatures.json").read_bytes())
        new = {k: v for k, v in alts.items() if "hitPoints" in v}
        if taken := sorted(units.keys() & new):
            sys.exit(f"{faction}: alternate ids {taken} are already taken")
        units.update(new)
    return units, opponents


def toa_pairs(units):
    """Alternates hand-balanced by the Tears of Ashan author, to calibrate the model."""
    toa = gen.Archive(gen.MODS / "tears-of-ashan/content.zip")
    pairs = []
    for name in toa.names:
        if name.startswith("config/creatures/") and "/lvl" in name and name.endswith("alt.json"):
            for cid, v in gen.loads(toa.read(name)).items():
                std = v.get("upgrades", [""])[0].split(":")[-1]
                if std in units and "hitPoints" in v:
                    units[f"toa:{cid}"] = v
                    pairs.append((std, f"toa:{cid}"))
    return pairs


NOT_LIVING = "UNDEAD NON_LIVING GARGOYLE MECHANICAL SIEGE_WEAPON".split()
TERROR_IMMUNE = NOT_LIVING + ["MIND_IMMUNITY"]
STUN_IMMUNE = "UNDEAD NON_LIVING GARGOYLE MIND_IMMUNITY".split()  # as the Courtyard's spell says


# VCMI 1.8 writes these abilities as a battle event script; the simulation knows the old names.
SCRIPTED_TYPES = {"lifeDrain": "LIFE_DRAIN", "fireShield": "FIRE_SHIELD", "rebirth": "REBIRTH",
                  "deathStare": "DEATH_STARE"}


def bonus_type(bonus):
    kind = bonus.get("type")
    if kind == "BATTLE_EVENT_TRIGGER":
        return SCRIPTED_TYPES.get(bonus.get("subtype"), kind)
    return kind


class Stack:
    def __init__(self, unit, count, position):
        self.unit, self.position = unit, position
        self.hp = unit["hitPoints"]
        self.full = self.pool = count * self.hp
        self.abilities = {}
        for a in unit.get("abilities", {}).values():
            # A propagated bonus acts on the hero or on other stacks, not on its owner.
            if isinstance(a, dict) and "type" in a and "propagator" not in a:
                self.abilities.setdefault(bonus_type(a), []).append(a)
        self.shooter = "SHOOTER" in self.abilities
        self.shots = unit.get("shots", 0) if self.shooter else 0
        self.retaliations = 0
        self.daze = self.poison = self.terror = 0.0
        self.weak = self.slow = self.exposed = 0.0

    def val(self, kind):
        return sum(a.get("val", 0) for a in self.abilities.get(kind, ()))

    def has(self, kind):
        return kind in self.abilities

    def max_retaliations(self):
        if self.has("UNLIMITED_RETALIATIONS"):
            return 99
        return 1 + self.val("ADDITIONAL_RETALIATION")

    def extra_attacks(self, ranged):
        total = 0
        for a in self.abilities.get("ADDITIONAL_ATTACK", ()):
            if ranged or a.get("effectRange") != "ONLY_DISTANCE_FIGHT":
                total += a.get("val", 1)
        return total


def hit(a, d, ranged, factor=1.0, moved=0):
    """One attack of stack a on stack d with the H3 damage formula (expected value)."""
    if a.pool <= 0 or d.pool <= 0:
        return 0.0
    u = a.unit
    damage = a.pool / a.hp * (u["damage"]["min"] + u["damage"]["max"]) / 2
    attack = u["attack"] - a.weak
    if not ranged:  # permanent Bloodlust: +3 basic, +6 above it
        attack += sum(3 if x.get("val") == 1 else 6
                      for x in a.abilities.get("BATTLE_EVENT_TRIGGER", ())
                      if x.get("subtype") == "enchanted"
                      and x.get("addInfo", {}).get("spell") == "bloodlust")
    # Frenzy before the unit's own hit: its defence is added to the attack. The spell ends with that hit, so the
    # enemy always meets the full defence.
    attack += sum(x.get("val", 0) / 100 * u["defense"]
                  for x in a.abilities.get("BATTLE_EVENT_TRIGGER", ())
                  if x.get("subtype") == "rn_selfBuffBeforeAttack"
                  and x.get("addInfo", {}).get("spell") == "frenzy")
    attack *= 1 - d.val("ENEMY_ATTACK_REDUCTION") / 100
    defense = d.unit["defense"] * (1 - a.val("ENEMY_DEFENCE_REDUCTION") / 100)
    # As in the engine: attack bonuses add up, reductions multiply one after another.
    bonus = min(COMBAT["attackPointDamageFactor"] * max(attack - defense, 0), COMBAT["attackPointDamageFactorCap"])
    if moved and a.has("JOUSTING") and not d.has("CHARGE_IMMUNITY"):
        bonus += a.val("JOUSTING") * moved / 100
    if a.val("LUCK") > 0:
        bonus += min(a.val("LUCK"), 3) / 24
    bonus += a.val("DOUBLE_DAMAGE_CHANCE") / 100
    damage *= (1 + bonus) * (1 - min(0.025 * max(defense - attack, 0), 0.7))
    kinds = (None, "damageTypeAll", "damageTypeRanged" if ranged else "damageTypeMelee")
    damage *= 1 - sum(x.get("val", 0) for x in d.abilities.get("GENERAL_DAMAGE_REDUCTION", ())
                      if x.get("subtype") in kinds) / 100
    damage *= factor * (1 - a.daze) * (1 + d.exposed) / (1 - d.poison)
    a.daze = 0.0
    dealt = min(damage, d.pool)
    d.pool -= dealt
    if a.has("LIFE_DRAIN") and not any(map(d.has, NOT_LIVING)):
        a.pool = min(a.full, a.pool + dealt * a.val("LIFE_DRAIN") / 100)
    for x in a.abilities.get("DESTRUCTION", ()):
        if x.get("subtype") == "destructionKillPercentage" and d.pool > 0:
            # Whole creatures only: 10% of a stack smaller than ten is nobody.
            kills = math.ceil(d.pool / d.hp) * x.get("addInfo", 0) // 100
            d.pool -= min(d.pool, x.get("val", 0) / 100 * kills * d.hp)
    for proc in a.abilities.get("SPELL_AFTER_ATTACK", ()):
        info = proc.get("addInfo")
        mode = info[1] if isinstance(info, list) and len(info) > 1 else 0
        if mode == (2 if ranged else 1):  # 1: only when shooting, 2: only in melee
            continue
        chance = proc.get("val", 0) / 100
        spell = str(proc.get("subtype", "")).lower()
        if "freez" in spell:
            d.daze = max(d.daze, chance)
        elif "stun" in spell and not any(map(d.has, STUN_IMMUNE)):
            # The target loses its turn and its retaliation.
            d.daze = max(d.daze, chance)
            d.terror = max(d.terror, chance)
        elif "poison" in spell:
            d.poison = min(0.5, d.poison + 0.1 * chance)
        elif "weakness" in spell:
            d.weak = max(d.weak, 3 * chance)
        elif "slow" in spell:
            d.slow = max(d.slow, 0.25 * chance)
        elif "mantisreduce" in spell:  # the target takes a fifth more damage
            d.exposed = min(0.2, d.exposed + 0.2 * chance)
        elif "speciallvl7" in spell:
            d.terror = max(d.terror, chance)
        elif "lightningbolt" in spell:
            # Without a specific power a creature's bolt does next to nothing.
            each = sum(x.get("val", 0) for x in a.abilities.get("SPECIFIC_SPELL_POWER", ())
                       if x.get("subtype") == "lightningBolt")
            d.pool -= min(d.pool, chance * each * a.pool / a.hp)
        elif "terroreye" in spell and not any(map(d.has, TERROR_IMMUNE)):
            d.terror = max(d.terror, chance)  # no retaliation from the target
    if not ranged and d.has("FIRE_SHIELD"):
        a.pool -= dealt * d.val("FIRE_SHIELD") / 100
    return dealt


def shot_factor(a, gap):
    return 0.5 if gap > 10 and not a.has("NO_DISTANCE_PENALTY") else 1.0


def act(a, d):
    gap = abs(a.position - d.position)
    if a.shots > 0 and (gap > 1 or a.has("FREE_SHOOTING")):
        for _ in range(1 + a.extra_attacks(ranged=True)):
            if a.shots <= 0:
                break
            a.shots -= 1
            answers = (d.shots > 0 and d.has("RANGED_RETALIATION")
                       and d.retaliations < d.max_retaliations())
            if answers and d.has("FIRST_STRIKE"):
                d.retaliations += 1
                d.shots -= 1
                hit(d, a, True, shot_factor(d, gap))
            hit(a, d, True, shot_factor(a, gap))
            if answers and not d.has("FIRST_STRIKE"):
                d.retaliations += 1
                d.shots -= 1
                hit(d, a, True, shot_factor(d, gap))
        return
    moved = 0
    if gap > 1:
        speed = a.unit["speed"] * (1 - a.slow)
        if gap - 1 > speed:
            a.position += math.copysign(speed, d.position - a.position)
            return
        moved = gap - 1
        a.position = d.position - math.copysign(1, d.position - a.position)

    def melee_factor(s):
        return 0.5 if s.shooter and not s.has("NO_MELEE_PENALTY") else 1.0

    def retaliate():
        if (not a.has("BLOCKS_RETALIATION") and d.pool > 0
                and d.retaliations < d.max_retaliations()):
            d.retaliations += 1
            hit(d, a, False, melee_factor(d) * (1 - d.terror))

    first = d.has("FIRST_STRIKE") and any(
        x.get("subtype") != "damageTypeRanged" for x in d.abilities["FIRST_STRIKE"])
    if first:
        retaliate()
    hit(a, d, False, melee_factor(a), moved)
    if not first:
        retaliate()
    for _ in range(a.extra_attacks(ranged=False)):
        hit(a, d, False, melee_factor(a))


def fight(mine, other, count, other_count, mine_first):
    a, b = Stack(mine, count, 0), Stack(other, other_count, START_GAP)
    faster = mine["speed"] > other["speed"] or (mine["speed"] == other["speed"] and mine_first)
    order = (a, b) if faster else (b, a)
    for _ in range(40):
        a.retaliations = b.retaliations = 0
        for x, y in (order, order[::-1]):
            if x.pool > 0 and y.pool > 0:
                act(x, y)
        if a.pool <= 0 or b.pool <= 0:
            break
    return a.pool / a.full - b.pool / b.full


def count_to_draw(mine, other):
    lo, hi = -8.0, 8.0  # log2 of the multiple of the opponent's weekly growth
    week = other.get("growth", 1)
    for _ in range(24):
        mid = (lo + hi) / 2
        count = week * 2 ** mid
        score = fight(mine, other, count, week, True) + fight(mine, other, count, week, False)
        lo, hi = (mid, hi) if score < 0 else (lo, mid)
    return week * 2 ** hi


def utility(unit):
    factor = 1.0
    for name, a in unit.get("abilities", {}).items():
        key = a.get("subtype") if name.startswith("castsym") else name
        kind = UTILITY_BY_TYPE.get(bonus_type(a), 1.0) if isinstance(a, dict) else 1.0
        extra = FACTION_UTILITY.get(unit.get("faction"))
        if extra:
            spell = a.get("subtype") if isinstance(a, dict) else None
            kind = extra.get(name, extra.get(spell, kind))
        factor *= UTILITY.get(key, UTILITY.get(name, kind))
    return factor


class Model:
    def __init__(self):
        self.units, self.opponents = load_units()

    def panel(self, level, town):
        return [o for o in self.opponents
                if self.units[o]["level"] == level and self.units[o]["faction"] != town]

    def strengths(self, unit):
        panel = self.panel(unit["level"], unit["faction"])
        return [utility(unit) / count_to_draw(unit, self.units[o]) for o in panel]

    def compare(self, std, alt):
        """(geometric mean of alt/std strength, worst, best, share of matchups alt does better)."""
        ratios = [b / a for a, b in zip(self.strengths(std), self.strengths(alt))]
        mean = math.exp(sum(map(math.log, ratios)) / len(ratios))
        return mean, min(ratios), max(ratios), sum(r > 1.02 for r in ratios) / len(ratios)


def correlation(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return cov / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))


def calibrate(model):
    power, ai = [], []
    for cid in model.opponents:
        unit = model.units[cid]
        values = model.strengths(unit)
        power.append(sum(map(math.log, values)) / len(values))
        ai.append(math.log(unit["aiValue"]))
    # Within one level the opponents are the same, so compare inside levels only.
    levels = [model.units[c]["level"] for c in model.opponents]
    for series in (power, ai):
        for level in set(levels):
            idx = [i for i, l in enumerate(levels) if l == level]
            mean = sum(series[i] for i in idx) / len(idx)
            for i in idx:
                series[i] -= mean
    print(f"model vs the game's AI value, {len(power)} upgraded creatures, within a level: "
          f"correlation {correlation(power, ai):.2f}")
    pairs = toa_pairs(model.units)
    means = sorted(model.compare(model.units[s], model.units[a])[0] for s, a in pairs)
    q = lambda p: means[round(p * (len(means) - 1))]
    print(f"Tears of Ashan's own {len(means)} alternate/standard pairs: median {q(.5):.2f}, "
          f"half of them between {q(.25):.2f} and {q(.75):.2f}")


def report(model):
    print(f"\n{'alternate':22}{'alt/std':>8}{'target':>7}{'worst':>7}{'best':>7}{'wins':>6}")
    result = {}
    for alts in gen.ALTS.values():
        for a in alts:
            std, alt = model.units[a["up"]], model.units[a["id"]]
            mean, low, high, share = model.compare(std, alt)
            result[a["id"]] = mean
            target = BOOSTED.get(a["id"], 1.0)
            flag = "" if abs(mean / target - 1) <= BAND else "  <-- out of band"
            print(f"{a['id']:22}{mean:8.2f}{target:7.2f}{low:7.2f}{high:7.2f}{share:6.0%}{flag}")
    return result


def town_profile(model):
    print("\ntown line-ups: shooters, flyers, mean speed, and the gain from picking the better "
          "upgrade on every level")
    for faction, alts in gen.ALTS.items():
        for label, key in (("standard", "up"), ("all alternates", "id")):
            line = [model.units[a[key]] for a in alts]
            kinds = [{x.get("type") for x in u.get("abilities", {}).values()} for u in line]
            print(f"  {faction:8}{label:15} shooters {sum('SHOOTER' in k for k in kinds)}, "
                  f"flyers {sum('FLYING' in k for k in kinds)}, "
                  f"speed {sum(u['speed'] for u in line) / len(line):.1f}")
        gains = [max(1.0, model.compare(model.units[a["up"]], model.units[a["id"]])[0])
                 for a in alts]
        print(f"  {faction:8}free choice: +{sum(gains) / len(gains) - 1:.1%} on average")


def variants(unit, design, std, base):
    """Small stat changes that keep the design: a stat never drops below the unupgraded unit and
    never crosses to the other side of the standard upgrade from where the alternate put it."""
    def allowed(value, ref, now, floor, reach):
        if value < floor or abs(value - ref) > reach:
            return False
        return (now - ref) * (value - ref) >= 0  # `now` is the hand-written design

    for stat, step, reach in (("hitPoints", max(1, round(std["hitPoints"] * 0.04)),
                               std["hitPoints"] * 0.25),
                              ("attack", 1, 4), ("defense", 1, 4)):
        for sign in (1, -1):
            value = unit[stat] + sign * step
            floor = min(base[stat], unit[stat])
            if allowed(value, std[stat], design[stat], floor, reach):
                changed = copy.deepcopy(unit)
                changed[stat] = value
                yield stat, value, changed
    step = max(1, round(std["damage"]["max"] * 0.05))
    for sign in (1, -1):
        changed = copy.deepcopy(unit)
        low = changed["damage"]["min"] = unit["damage"]["min"] + sign * step
        high = changed["damage"]["max"] = unit["damage"]["max"] + sign * step
        if (low >= max(1, min(base["damage"]["min"], unit["damage"]["min"]))
                and abs(high - std["damage"]["max"]) <= max(2, std["damage"]["max"] * 0.3)):
            yield "damage", (low, high), changed


def tune(model, means):
    """Return {alternate id: stat changes} that bring outliers to their targets."""
    print("\ntuning (one stat step per round, the one that lands closest to the target)")
    result = {}
    for alts in gen.ALTS.values():
        for a in alts:
            std, unit = model.units[a["up"]], model.units[a["id"]]
            base, design = model.units[a["base"]], model.units[a["id"]]
            mean, changes, target = means[a["id"]], {}, BOOSTED.get(a["id"], 1.0)
            if abs(mean / target - 1) <= SLACK:
                continue
            for _ in range(30):
                options = [(abs(math.log(model.compare(std, c)[0] / target)), s, v, c)
                           for s, v, c in variants(unit, design, std, base)]
                if not options:
                    break
                error, stat, value, changed = min(options, key=lambda o: o[0])
                if error >= abs(math.log(mean / target)) - 1e-6:
                    break
                unit, mean, changes[stat] = changed, model.compare(std, changed)[0], value
                if abs(mean / target - 1) <= SLACK / 2:
                    break
            result[a["id"]] = changes
            print(f"  {a['id']:22} -> {mean:.2f} (target {target:.2f}) with {changes}")
    return result


def main():
    model = Model()
    calibrate(model)
    means = report(model)
    town_profile(model)
    if "--tune" in sys.argv:
        tune(model, means)


if __name__ == "__main__":
    main()
