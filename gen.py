#!/usr/bin/env python3
"""Generate the submods of antagarich-reforged with a second upgrade for the creatures of twelve towns: Factory,
Bulwark, Asylum, Abyss, Courtyard, Preserve, Forge, Highlands, Ruins, Cathedral, Atlantis and
Fairy.

Edit ALTS to change balance, then run: python3 -I gen.py
Set VCMI_MODS to read and write another Mods directory.
Each alternate starts as a copy of the standard upgrade (HotA stats plus the Tears of Ashan
rebalance, or the town mod's stats) and keeps its cost, growth, aiValue and fightValue.
The Highlands, Ruins, Cathedral, Factory, Bulwark, Asylum, Preserve, Fairy and Atlantis units also get a
new element, drawn by altart.
"""
import collections
import colorsys
import copy
import functools
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves this directory out
import altart  # noqa: E402
from altart import cathedral, commanders, hall, heroes, hound, renner, siren, souleater  # noqa: E402

MODS = Path(os.environ.get("VCMI_MODS") or Path.home() / ".var/app/eu.vcmi.VCMI/data/vcmi/Mods")
# archives of the mods whose figures the commanders of altart/commanders.py are made from
SOURCES = Path(os.environ.get("VCMI_ART_SOURCES") or Path.home() / ".cache/vcmi-mods-sources")

# our mod in the Mods directory; every mod built here is a submod of it
REFORGED = "antagarich-reforged"
SUBMODS = Path(REFORGED, "mods")

SPELL_AFTER = "SPELL_AFTER_ATTACK"


# Polish texts of the stack experience bonuses, in the order of the creature's "stackExperience";
# the Forge mod has them in English only.
STACK_EXPERIENCE_PL = {
    "towerShield": ["{Szybkość}\nDo +1 Szybkości.",
        "{Odporność na ataki dystansowe}\nDo 10% mniej obrażeń od ataków dystansowych."],
    "forgeSniper": ["{Cios śmierci}\nDo 30% szans na podwójne obrażenia podstawowe."],
    "bloodSucker": ["{Szybkość}\nDo +1 Szybkości."],
    "siegeBombardier": ["{Osłabienie}\nDo 60% szans po ataku.",
        "{Promień osłabienia}\nDo 25% szans po ataku."],
    "assaultKnight": ["{Odporność na ataki dystansowe}\nDo 25% mniej obrażeń od ataków dystansowych."],
    "bulwarkMachine": ["{Regeneracja}\nDo +150 PŻ przywracanych co rundę.",
        "{Szarża}\n+3% obrażeń za każdy heks przebyty przed atakiem."],
}

# Polish texts of abilities kept from the usual upgrade, where the text of its own mod is wrong.
ABILITIES_PL = {
    "duneDevourer": {
        "teleports": "{Podkop}\nPrzekopuje się w zasięgu szybkości, omijając przeszkody."},
    # the texts of the upgrades these copy name the original unit
    "ftRedCap": {
        "unbelievalbeLuck": "{Podwójne szczęście}\nSzczęście Krwawych skrzatów, także ujemne, liczy się podwójnie."},
    "ftDuskAurora": {
        "selfLuck": "{Dodatnie szczęście}\nSzczęście Zorzy wieczornej nie spada poniżej +1.",
        "selfmorale": "{Dodatnie morale}\nMorale Zorzy wieczornej nie spada poniżej +1."},
    # the second enchanter spell is hidden, so this text names both
    "ftThornSeer": {
        "castsCurse": "{Czarodziej}\nCo 3 rundy rzuca na wrogów masową Klątwę albo Słabość."},
}


def life_drain(val):
    return {"type": "BATTLE_EVENT_TRIGGER", "subtype": "lifeDrain", "val": val}


def fire_shield(val):
    # "stacking" as in the game's own fire shields: the spell does not add to the ability
    return {"type": "BATTLE_EVENT_TRIGGER", "subtype": "fireShield", "val": val,
            "stacking": "fireShield"}

# Alternates an enemy cannot strike as they walk away, and alternates that take no extra damage
# from flanking or backstab. Both bonus types need our fork of the engine.
SLIPPERY = ("venomDancer", "hunterMantis", "packWolf", "razorOrnia", "bloodSucker", "saboteur",
            "nightFalcon", "venomCockatrice", "tritonSkirmisher", "ftNightFae")
GUARDED = ("towerShield", "bulwarkCrab", "bloodOctopus", "ironHomunculus", "bastionArmadillo",
           "guardianAutomaton", "huskarl", "mossColossus", "penitentKnight", "mirrorPraetorian")

# The abilities an alternate gains and loses against the usual upgrade, for its Polish description.
# Keep in step with "drop" and "add" in ALTS, SLIPPERY and GUARDED.
DIFFERENCE_PL = {
    "halflingSharpshooter": "zyskuje: Pełny zasięg, Ostrzał oblężniczy; traci: rzut granatem",
    "saboteur": "zyskuje: Ignorowanie Obrony (30%), Nieuchwytność; traci: Naprawa",
    "bastionArmadillo": "zyskuje: Dodatkowy Odwet, Czujność",
    "guardianAutomaton": "zyskuje: Wieczne kontrataki, Czujność; traci: Pierwsze Uderzenie",
    "duneDevourer": "zyskuje: zatrucie po ataku (30%); traci: Pożeranie zwłok",
    "duelist": "zyskuje: podwójny strzał; traci: kontratak strzałem, Wieczne kontrataki, Pierwszy Strzał",
    "azureCouatl": "zyskuje: odporność na zaklęcia 1.–3. poziomu; traci: Medytacja",
    "bulwarkDreadnought": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz, Wieczne kontrataki; traci: Udar",
    "koboldGuard": "traci: wytwarzanie złota",
    "warRam": "zyskuje: Szarża (+5% obrażeń za heks); traci: Aura obrażeń od zaklęć",
    "frostElf": "zyskuje: Zamrażający strzał (15%); traci: Strzał w zwarciu",
    "yetiBerserker": "zyskuje: Ignorowanie Obrony (40%); traci: rzucanie Run szarży i Run egzorcyzmu",
    "warShaman": "zyskuje: rzucanie Żądzy krwi, Pełny zasięg; traci: Zamrażający strzał, "
                 "rzucanie Run kontroli i Run gromu",
    "ragingMammoth": "traci: premia do obrony po akcji obrony",
    "glacierJotunn": "zyskuje: Dodatkowy Odwet, odporność na Lodowy pocisk i Pierścień mrozu; "
                     "traci: rzucanie Teleportacji, Redukcja szybkości lotu",
    "nightWarden": "zyskuje: Pierwszeństwo Kontrataku",
    "venomDancer": "zyskuje: zatrucie po ataku (30%), Brak możliwości kontrataku, Nieuchwytność; "
                   "traci: Atak w trzech kierunkach",
    "rendingHunter": "zyskuje: Ignorowanie Obrony (40%), Ostrzał oblężniczy; traci: Pełny zasięg",
    "soulEater": "zyskuje: wysysanie życia (50%); traci: Przygnębienie po ataku",
    "oathCrusader": "zyskuje: Wieczne kontrataki; traci: szansa na podwójne obrażenia",
    "dreadMare": "zyskuje: Szarża (+5% obrażeń za heks), Wieczne kontrataki; "
                 "traci: Oko grozy po ataku, Przywołanie upiorów",
    "starWalker": "zyskuje: odporność na zaklęcia 1.–3. poziomu, Ignorowanie Obrony (40%); "
                  "traci: wysysanie życia",
    "razorOrnia": "zyskuje: Ignorowanie Obrony (40%), Nieuchwytność; traci: piorun po ataku",
    "bulwarkCrab": "zyskuje: Wieczne kontrataki, Czujność; traci: drugi atak",
    "lanceSeahorse": "zyskuje: Szarża (+5% obrażeń za heks); traci: Pech po ataku",
    "venomAurelia": "zyskuje: zatrucie po ataku (30%); traci: piorun po ataku",
    "bloodOctopus": "zyskuje: wysysanie życia (60%), Czujność; traci: regeneracja, Brak możliwości kontrataku",
    "yuanTiGuardian": "zyskuje: Pierwszeństwo Kontrataku, Dodatkowy Odwet; traci: Ignorowanie Obrony",
    "trenchWorm": "zyskuje: odporność na zaklęcia 1.–3. poziomu; traci: unieruchomienie po ataku",
    "heartPiercer": "zyskuje: Ignorowanie Obrony (40%); traci: ogłuszenie po ataku",
    "ironHomunculus": "zyskuje: Dodatkowy Odwet, Czujność; traci: Wzmacniacz zaklęć",
    "flameSalamander": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz",
    "royalSharpshooter": "zyskuje: Pełny zasięg, Ostrzał oblężniczy; traci: Ignorowanie Obrony",
    "thornMandrake": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz; traci: Wskrzeszenie Pnączy",
    "duskJabberwock": "zyskuje: Brak możliwości kontrataku, odporność na zaklęcia 1.–3. poziomu; "
                      "traci: Zniszczenie, Strach",
    "gnomeSlinger": "zyskuje: Pełny zasięg",
    "packWolf": "zyskuje: drugi atak, Nieuchwytność",
    "sabretooth": "zyskuje: Szarża (+5% obrażeń za heks); traci: Pierwszeństwo Kontrataku",
    "thornWaspwort": "zyskuje: podwójny strzał; traci: Osłabienie, Spowolnienie i zatrucie po ataku",
    "hunterMantis": "zyskuje: Brak możliwości kontrataku, Nieuchwytność; traci: Przebicie pancerza po ataku",
    "groveArcher": "zyskuje: podwójny strzał; traci: atak czarem, premie dla wilków i tygrysów",
    "emeraldDragon": "zyskuje: Zionięcie, Dodatkowy Odwet; traci: zionięcie pryzmatyczne",
    "towerShield": "zyskuje: Wieczne kontrataki, 15% mniej obrażeń od strzałów, Czujność",
    "forgeSniper": "zyskuje: Pełny zasięg; traci: Brak kary wręcz",
    "bloodSucker": "zyskuje: wysysanie życia (50%), Nieuchwytność; traci: Atak w trzech kierunkach",
    "siegeBombardier": "zyskuje: Ostrzał oblężniczy, Ignorowanie Obrony (30%); traci: stały czar Zabójca",
    "assaultKnight": "zyskuje: Szarża (+5% obrażeń za heks)",
    "bulwarkMachine": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz, Wieczne kontrataki; "
                      "traci: zranienie celu po ataku",
    "runeAxeman": "zyskuje: Ignorowanie Obrony (40%); traci: Redukcja obrażeń, Postawa obronna",
    "whaler": "zyskuje: zaawansowane Spowolnienie po strzale (50%)",
    "huskarl": "zyskuje: Wieczne kontrataki, Czujność; traci: drugi atak, rzucanie Szału",
    "nightFalcon": "zyskuje: Brak możliwości kontrataku, Nieuchwytność; "
                   "traci: Lodowy pocisk po ataku, odporność na magię wody",
    "arenaChampion": "zyskuje: Pierwszeństwo Kontrataku, Dodatkowy Odwet; "
                     "traci: Atak w trzech kierunkach, Brak możliwości kontrataku",
    "jarl": "zyskuje: Ignorowanie Obrony (30%); traci: rzucanie Znaku ognia",
    "obsidianDragon": "zyskuje: odporność na zaklęcia 1.–3. poziomu, brak wrażliwości na wodę; "
                      "traci: płynny ogień po ataku, Tarcza ognia",
    "fallenValkyrie": "zyskuje: wysysanie życia (50%); traci: ogniste pociski, rzucanie Boskiej siły",
    "tribalWarrior": "zyskuje: drugi atak; traci: strzelanie, Ostrzał oblężniczy",
    "venomCockatrice": "zyskuje: zatrucie po ataku (30%), Nieuchwytność; traci: skamienienie celu po ataku",
    "greenwoodArcher": "zyskuje: Pełny zasięg; traci: Saper",
    "ragingKelpie": "zyskuje: Szarża (+5% obrażeń za heks); "
                    "traci: Chwyt wodorostów po ataku, odporność na wrogą magię wody",
    "ravenousWendigo": "zyskuje: wysysanie życia (50%); traci: Szał przed atakiem",
    "mossColossus": "zyskuje: Wieczne kontrataki, Czujność; traci: kruszenie murów",
    "flagellant": "zyskuje: drugi atak; traci: wytwarzanie złota",
    "tormentor": "zyskuje: zaawansowane Osłabienie po ataku (40%); traci: stała Żądza krwi",
    "hereticHunter": "zyskuje: Ignorowanie Obrony (40%); traci: Nienawidzi demonów, Nienawidzi nieumarłych",
    "threeHeadedChimera": "zyskuje: Atak w trzech kierunkach; "
                          "traci: osłabianie ataku wroga, mniejsze obrażenia od magii ziemi",
    "exorcist": "zyskuje: podwójny strzał; traci: strzał piorunem, rzucanie Modlitwy",
    "penitentKnight": "zyskuje: Wieczne kontrataki, Czujność; "
                      "traci: Nienawidzi nieumarłych, rzucanie Boskiej siły i Świętego słowa",
    "arbiter": "zyskuje: Brak możliwości kontrataku; traci: czary rzucane po ataku",
    "tritonSkirmisher": "zyskuje: Ignorowanie Obrony (40%), Nieuchwytność; traci: Dodatkowy Odwet",
    "tideImpaler": "zyskuje: Ignorowanie Obrony (40%), Pełny zasięg; traci: Spowolnienie po ataku",
    "stormHippocampus": "zyskuje: Szarża (+5% obrażeń za heks); traci: Atak i Powrót",
    "mirrorPraetorian": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz, Czujność; traci: mniejsze obrażenia od strzałów",
    "stormOracle": "zyskuje: podwójny strzał; traci: Brak kary wręcz, rzucanie Uleczenia",
    "inkKraken": "zyskuje: Brak możliwości kontrataku; traci: Atak w trzech kierunkach",
    "maelstromLeviathan": "zyskuje: atak wszystkich sąsiednich wrogów; traci: Zionięcie, odporność na magię Wody",
    "ftNightFae": "zyskuje: Brak możliwości kontrataku, Nieuchwytność; traci: Spowolnienie i Magiczną girlandę po ataku",
    "ftRedCap": "zyskuje: Ignorowanie Obrony (40%); traci: rzucanie Fortuny",
    "ftDuskStag": "zyskuje: Szarża (+4% obrażeń za heks); traci: Słoneczna moc po ataku",
    "ftStormSylph": "zyskuje: Piorun po ataku (20%); traci: Brak możliwości kontrataku",
    "ftThornSeer": "zyskuje: rzucanie Klątwy i Słabości na wrogów; traci: rzucanie Błogosławieństwa, Tarczy i Kamiennej skóry",
    "ftThornQueen": "zyskuje: odbicie 20% obrażeń otrzymanych wręcz, dodatkowy kontratak; traci: rzucanie Kontrataku, Aura odporności na zaklęcia",
    "ftDuskAurora": "zyskuje: wysysanie życia (20%); traci: Święte uzdrowienie",
}

# base/up: creature ids in the mod that defines the town. set: stats that differ from `up`.
# drop: ability names removed from `up`. add: abilities added. en/pl: (singular, plural).
# dropExp: bonus types removed from the stack experience of `up`.
# level: the town level, where it is not the position in the list.
ALTS = {
    "factory": [
        dict(id="halflingSharpshooter", base="halfling", up="halflingGrenadier",
             en=("Halfling Sharpshooter", "Halfling Sharpshooters"),
             pl=("Niziołek wyborowy", "Niziołki wyborowe"),
             set=dict(hitPoints=5, attack=8, defense=3, damage=(1, 2)), drop=["throwingGrenade"],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"},
                  "noWallPenalty": {"type": "NO_WALL_PENALTY"}}),
        dict(id="saboteur", base="hotaMechanic", up="hotaEngineer",
             en=("Saboteur", "Saboteurs"), pl=("Sabotażysta", "Sabotażyści"),
             set=dict(attack=8, defense=4, speed=7, hitPoints=15, damage=(3, 4)),
             drop=["repair", "castLength", "spellpoints"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 30}}),
        dict(id="bastionArmadillo", base="armadillo", up="bellwetherArmadillo",
             en=("Bastion Armadillo", "Bastion Armadillos"),
             pl=("Pancernik bastionowy", "Pancerniki bastionowe"),
             set=dict(attack=5, defense=13, speed=5, damage=(3, 5), hitPoints=23), drop=[],
             add={"extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="guardianAutomaton", base="automaton", up="sentinelAutomaton",
             en=("Guardian Automaton", "Guardian Automatons"),
             pl=("Automat strażniczy", "Automaty strażnicze"),
             set=dict(attack=12, defense=14, damage=(8, 8), hitPoints=37), drop=["firstStrike"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="duneDevourer", base="sandworm", up="olgoiKhorkhoi",
             en=("Dune Devourer", "Dune Devourers"), pl=("Pożeracz wydm", "Pożeracze wydm"),
             set=dict(attack=15, damage=(14, 17), hitPoints=56), drop=["castsymMeditation", "castsCount"],
             add={"venom": {"type": SPELL_AFTER, "subtype": "spell.poison", "val": 30}}),
        dict(id="duelist", base="gunslinger", up="bountyHunter",
             en=("Duelist", "Duelists"), pl=("Pojedynkowicz", "Pojedynkowicze"),
             set=dict(attack=21, damage=(11, 15), hitPoints=74, defense=16),
             drop=["rangedRetaliation", "unlimitedRetaliation", "firstStrike"],
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1,
                                 "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="azureCouatl", base="hotaCouatl", up="crimsonCouatl",
             en=("Azure Couatl", "Azure Couatls"), pl=("Lazurowy Koatl", "Lazurowe Koatle"),
             set=dict(speed=13, hitPoints=216, defense=19), drop=["castsymMeditation", "castsCount", "spellpower"],
             add={"spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3}}),
        dict(id="bulwarkDreadnought", base="hotaDreadnought", up="hotaJuggernaut",
             en=("Iron Colossus", "Iron Colossi"), pl=("Żelazny kolos", "Żelazne kolosy"),
             set=dict(speed=7, hitPoints=318, defense=25),
             drop=["heatStroke", "casts"],
             add={"hotPlating": fire_shield(20),
                  "tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
    ],
    "bulwark": [
        dict(id="koboldGuard", base="kobold", up="koboldForeman",
             en=("Kobold Guard", "Kobold Guards"), pl=("Kobold strażnik", "Koboldy strażnicy"),
             set=dict(defense=7, hitPoints=8, attack=7),
             drop=["generateGold"], add={}),
        dict(id="warRam", base="mountainRam", up="argali",
             en=("War Ram", "War Rams"), pl=("Baran bojowy", "Barany bojowe"),
             set=dict(attack=9, hitPoints=17), drop=["spellDamageIncreaseAura"],
             add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="frostElf", base="snowElf", up="steelElf",
             en=("Frost Elf", "Frost Elves"), pl=("Mroźny elf", "Mroźne elfy"),
             set=dict(attack=9, defense=8, shots=12, damage=(4, 6), hitPoints=19), drop=["noRangeBlock"],
             add={"freezingShot": {"type": SPELL_AFTER, "subtype": "freezingShot", "val": 15,
                                   "addInfo": [0, 1]}}),
        dict(id="yetiBerserker", base="yeti", up="yetiRunemaster",
             en=("Yeti Berserker", "Yeti Berserkers"), pl=("Yeti berserker", "Yeti berserkerzy"),
             set=dict(attack=13, defense=8, damage=(9, 11), hitPoints=45),
             drop=["castRuneOfCharge", "castRuneOfExorcism", "runePower", "spellpoints"],
             add={"crush": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="warShaman", base="shaman", up="greatShaman",
             en=("War Shaman", "War Shamans"), pl=("Szaman wojenny", "Szamani wojenni"),
             set=dict(damage=(11, 14), hitPoints=40, attack=14), drop=["castRuneOfControl", "castRuneOfThunderclap", "freezingShot"],
             add={"castBloodlust": {"type": "SPELLCASTER", "subtype": "spell.bloodlust", "val": 2},
                  "noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="ragingMammoth", base="mammoth", up="warMammoth",
             en=("Raging Mammoth", "Raging Mammoths"),
             pl=("Rozjuszony mamut", "Rozjuszone mamuty"),
             set=dict(attack=16, defense=16, damage=(15, 21), hitPoints=130),
             drop=["defenseBonusWhileDefending", "showTheIcon"],
             add={}),
        dict(id="glacierJotunn", base="jotunn", up="jotunnWarlord",
             en=("Glacier Jotunn", "Glacier Jotunns"),
             pl=("Jotun lodowcowy", "Jotuny lodowcowe"),
             set=dict(speed=9, hitPoints=300, damage=(40, 50)),
             drop=["castsTeleport", "casts", "flyerReduction", "improvedWindAura"],
             add={"extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1},
                  "immuneToIceBolt": {"type": "SPELL_IMMUNITY", "subtype": "spell.iceBolt"},
                  "immuneToFrostRing": {"type": "SPELL_IMMUNITY", "subtype": "spell.frostRing"}}),
    ],
    "asylum": [
        dict(id="nightWarden", base="darksquire", up="darkguard",
             en=("Night Warden", "Night Wardens"), pl=("Nocny wartownik", "Nocni wartownicy"),
             set=dict(attack=3, defense=4, speed=5, hitPoints=7), drop=[],
             add={"firstStrike": {"type": "FIRST_STRIKE"}}),
        dict(id="venomDancer", base="winddancer", up="shadowdancer",
             en=("Venom Dancer", "Venom Dancers"), pl=("Tancerka jadu", "Tancerki jadu"),
             set=dict(speed=9, hitPoints=15, damage=(2, 2)), drop=["multiAttack"],
             add={"venom": {"type": SPELL_AFTER, "subtype": "spell.poison", "val": 30},
                  "blockRetaliation": {"type": "BLOCKS_RETALIATION"}}),
        dict(id="rendingHunter", base="shadowhunter", up="phantomhunter",
             en=("Rending Hunter", "Rending Hunters"), pl=("Łowca przebijacz", "Łowcy przebijacze"),
             set=dict(shots=12, damage=(5, 8), hitPoints=22, defense=8), drop=["noDistancePenalty"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40},
                  "noWallPenalty": {"type": "NO_WALL_PENALTY"}}),
        dict(id="soulEater", base="sadphanton", up="sorrowphanton",
             en=("Soul Eater", "Soul Eaters"), pl=("Pożeracz dusz", "Pożeracze dusz"),
             set=dict(speed=10, attack=10, defense=11, hitPoints=27, damage=(5, 9)), drop=["caster"],
             add={"drainsLife": life_drain(50)}),
        dict(id="oathCrusader", base="spiritcrus", up="soulcrus",
             en=("Oath Crusader", "Oath Crusaders"),
             pl=("Krzyżowiec przysięgi", "Krzyżowcy przysięgi"),
             set=dict(defense=18, hitPoints=50, speed=7, damage=(16, 20)), drop=["deathStrike"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="dreadMare", base="asnightmare", up="shadowmare",
             en=("Dread Mare", "Dread Mares"), pl=("Klacz zgrozy", "Klacze zgrozy"),
             set=dict(speed=9, hitPoints=95, damage=(18, 24), attack=17, defense=19), drop=["petrify", "summons40HP", "resurrects", "castsAmount"],
             add={"charge": {"type": "JOUSTING", "val": 5},
                  "tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="starWalker", base="plwalker", up="voidwalker",
             en=("Star Walker", "Star Walkers"), pl=("Wędrowiec gwiezdny", "Wędrowcy gwiezdni"),
             set=dict(speed=13, hitPoints=194, damage=(35, 50)), drop=["drainsLife"],
             add={"spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3},
                  "armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
    ],
    "abyss": [
        dict(id="razorOrnia", base="tbirdvulgaris", up="tbirdelectric",
             en=("Razor Ornia", "Razor Ornias"), pl=("Szponiasta ornia", "Szponiaste ornie"),
             set=dict(speed=10, damage=(2, 4), hitPoints=8, defense=5),
             drop=["spellAfterAttack", "lightningBoltPOwer"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="bulwarkCrab", base="abyssSandCrab", up="abyssAbyssalCrab",
             en=("Reef Crab", "Reef Crabs"), pl=("Krab rafowy", "Kraby rafowe"),
             set=dict(defense=10, hitPoints=21, damage=(3, 6)), drop=["extraAttack"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="lanceSeahorse", base="abyssSeahorse", up="abyssHyppocamph",
             en=("Charging Seahorse", "Charging Seahorses"),
             pl=("Szarżujący konik morski", "Szarżujące koniki morskie"),
             set=dict(damage=(4, 7), defense=10), drop=["spellAfterAttack"],
             add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="venomAurelia", base="abyssDeepwaterJellyfish", up="abyssAbyssalJellyfish",
             en=("Venom Aurelia", "Venom Aurelias"), pl=("Jadowita aurelia", "Jadowite aurelie"),
             set=dict(attack=9, defense=9), drop=["castlightningBolt"],
             add={"venom": {"type": SPELL_AFTER, "subtype": "spell.poison", "val": 30}}),
        dict(id="bloodOctopus", base="abyssGiantOctopus", up="abyssAbyssalGiantOctopus",
             en=("Blood Octopus", "Blood Octopuses"),
             pl=("Krwawa ośmiornica", "Krwawe ośmiornice"),
             set=dict(damage=(17, 20), hitPoints=61, defense=20), drop=["regeneration", "noRetaliation"],
             add={"drainsLife": life_drain(60)}),
        dict(id="yuanTiGuardian", base="abyssYuanTiWarrior", up="abyssYuanTiLeader",
             en=("Yuan-Ti Guardian", "Yuan-Ti Guardians"),
             pl=("Strażnik Yuan-Ti", "Strażnicy Yuan-Ti"),
             set=dict(speed=7), drop=["enemyDefenceReduction"],
             add={"firstStrike": {"type": "FIRST_STRIKE"},
                  "extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="trenchWorm", base="abyssSeaWorm", up="abyssOceanWorm",
             en=("Trench Worm", "Trench Worms"), pl=("Robak głębinowy", "Robaki głębinowe"),
             set=dict(speed=11, hitPoints=240, defense=23), drop=["binds"],
             add={"spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3}}),
    ],
    "courtyard": [
        dict(id="heartPiercer", base="cupid", up="graniteCupid",
             en=("Obsidian Cupid", "Obsidian Cupids"),
             pl=("Obsydianowy Kupidyn", "Obsydianowe Kupidyny"),
             set=dict(defense=7, attack=5, damage=(2, 4), hitPoints=10), drop=["stun"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="ironHomunculus", base="homunculus", up="gildedHomunculus",
             en=("Iron Homunculus", "Iron Homunculi"),
             pl=("Żelazny Homunkul", "Żelazne Homunkule"),
             set=dict(hitPoints=21, attack=10), drop=["increasedSpellDamage"],
             add={"extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="flameSalamander", base="fireNewt", up="salamander",
             en=("Flame Salamander", "Flame Salamanders"),
             pl=("Płonąca Salamandra", "Płonące Salamandry"),
             set=dict(defense=9), drop=[], add={"fireShield": fire_shield(20)}),
        dict(id="royalSharpshooter", base="arquebusier", up="musketeer",
             en=("Sharpshooter Guard", "Sharpshooter Guards"),
             pl=("Gwardzista wyborowy", "Gwardziści wyborowi"),
             set=dict(attack=12), drop=["defenseReduction"],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"},
                  "noWallPenalty": {"type": "NO_WALL_PENALTY"}}),
        dict(id="thornMandrake", level=6, base="mandrake", up="regalMandrake",
             en=("Thorn Mandrake", "Thorn Mandrakes"),
             pl=("Cierniowa Mandragora", "Cierniowe Mandragory"),
             set=dict(hitPoints=74), drop=["reviveVines", "casts", "power"],
             add={"thorns": fire_shield(20)}),
        dict(id="duskJabberwock", level=7, base="jabberwock", up="monstrousJabberwock",
             en=("Dusk Jabberwock", "Dusk Jabberwocks"),
             pl=("Zmierzchowy Jabberwok", "Zmierzchowe Jabberwoki"),
             set=dict(damage=(31, 41), hitPoints=195, attack=26), drop=["decimation", "fearful"],
             add={"noRetaliation": {"type": "BLOCKS_RETALIATION"},
                  "spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3}}),
    ],
    "preserve": [
        dict(id="gnomeSlinger", base="halflings", up="hobbit",
             en=("Gnome Lanternman", "Gnome Lanternmen"), pl=("Gnom latarnik", "Gnomy latarnicy"),
             set=dict(shots=12, attack=4, damage=(1, 2)), drop=[],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="packWolf", base="treelurker", up="caveleaper",
             en=("Pack Wolf", "Pack Wolves"), pl=("Wilk stadny", "Wilki stadne"),
             set=dict(damage=(2, 3), hitPoints=15, attack=7), drop=[],
             add={"doubleStrike": {"type": "ADDITIONAL_ATTACK", "val": 1}}),
        dict(id="sabretooth", base="magiceye", up="misfortuneeye",
             en=("Sabretooth", "Sabretooths"),
             pl=("Tygrys szablozębny", "Tygrysy szablozębne"),
             set=dict(defense=9), drop=["firstStrike"],
             add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="thornWaspwort", base="foxdruid", up="highdruid",
             en=("Thorn Waspwort", "Thorn Waspworts"),
             pl=("Cierniowa Osorośl", "Cierniowe Osorośla"),
             set=dict(damage=(5, 10), defense=9, attack=11),
             drop=["castsWeakness", "castsSlow", "castsDisruptingRay"],
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1,
                                 "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="hunterMantis", base="hippogryph", up="grimhippo",
             en=("Crimson Mantis", "Crimson Mantises"),
             pl=("Karmazynowa Modliszka", "Karmazynowe Modliszki"),
             set=dict(defense=10, hitPoints=45, attack=11, damage=(10, 12)), drop=["castMisfortune"],
             add={"noRetaliation": {"type": "BLOCKS_RETALIATION"}}),
        dict(id="groveArcher", base="fairybear", up="mysticalbear",
             en=("Grove Guardian", "Grove Guardians"),
             pl=("Strażniczka gaju", "Strażniczki gaju"),
             set=dict(attack=16, hitPoints=55, damage=(12, 15)), drop=["throwingStorm", "wolfbonus", "tigerBonus"],
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1,
                                 "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="emeraldDragon", base="treant", up="ancienttreant",
             en=("Emerald Dragon", "Emerald Dragons"),
             pl=("Szmaragdowy Smok", "Szmaragdowe Smoki"),
             set=dict(damage=(36, 50), attack=24, hitPoints=210), drop=["prismBreath"],
             add={"fireBreath": {"type": "TWO_HEX_ATTACK_BREATH"},
                  "extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
    ],
    "forge": [
        dict(id="towerShield", base="recruit", up="militian",
             en=("Shield Wall", "Shield Walls"),
             pl=("Pawężnik niezłomny", "Pawężnicy niezłomni"),
             set=dict(), drop=[],
             # Never tires of striking back, but its shield stops fewer arrows.
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"},
                  "immuneToArrow": {"type": "GENERAL_DAMAGE_REDUCTION",
                                    "subtype": "damageTypeRanged", "val": 15}}),
        dict(id="forgeSniper", base="thug", up="mercenary",
             en=("Marksman", "Marksmen"), pl=("Snajper", "Snajperzy"),
             set=dict(damage=(3, 6), defense=5), drop=["NoMeleePenalty"],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="bloodSucker", level=4, base="brainSucker", up="soulSucker",
             en=("Blood Sucker", "Blood Suckers"),
             pl=("Wysysacz krwi", "Wysysacze krwi"),
             set=dict(), drop=["three_headed_attack"],
             add={"drainsLife": life_drain(50)}),
        dict(id="siegeBombardier", level=5, base="stinger", up="bruiser",
             en=("Siege Bombardier", "Siege Bombardiers"),
             pl=("Bombardier oblężniczy", "Bombardierzy oblężniczy"),
             set=dict(), drop=["slayer"],
             add={"noWallPenalty": {"type": "NO_WALL_PENALTY"},
                  "armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 30}}),
        dict(id="assaultKnight", level=6, base="jumpSoldier", up="jumpTrooper",
             en=("Assault Knight", "Assault Knights"),
             pl=("Rycerz szturmowy", "Rycerze szturmowi"),
             set=dict(damage=(23, 28)), drop=[], add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="bulwarkMachine", level=7, base="juggernaut", up="dreadnought",
             en=("Annihilator", "Annihilators"), pl=("Anihilator", "Anihilatorzy"),
             set=dict(hitPoints=243, defense=33), drop=["special"],
             add={"fireShield": fire_shield(20),
                  "tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
    ],
    "highlands": [
        dict(id="runeAxeman", base="bdefender", up="bmountainguard",
             en=("Rune Axeman", "Rune Axemen"), pl=("Topornik runiczny", "Topornicy runiczni"),
             set=dict(attack=4, defense=3, damage=(2, 3), hitPoints=9),
             drop=["damageReduction", "defenseStance"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="whaler", base="bjaveliner", up="bharpooner",
             en=("Whaler", "Whalers"), pl=("Wielorybnik", "Wielorybnicy"),
             set=dict(attack=6, defense=5, damage=(3, 4), hitPoints=10), drop=[],
             # advanced Slow, on shots only
             add={"lineHarpoon": {"type": SPELL_AFTER, "subtype": "spell.slow", "val": 50,
                                  "addInfo": [2, 1]}}),
        dict(id="huskarl", base="bbrute", up="bberserker",
             en=("Huskarl", "Huskarls"), pl=("Huskarl", "Huskarlowie"),
             set=dict(hitPoints=30, defense=10, damage=(5, 8), speed=6),
             drop=["extraAttack", "barbarity", "castsCount"],
             dropExp=["BATTLE_EVENT_TRIGGER"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="nightFalcon", base="bsnowbird", up="bblizzardbird",
             en=("Flame Falcon", "Flame Falcons"), pl=("Sokół płomienny", "Sokoły płomienne"),
             set=dict(damage=(7, 9), hitPoints=37),
             drop=["thunderOnAttack", "thunderStrength", "immuneToWater"],
             add={"noRetaliation": {"type": "BLOCKS_RETALIATION"}}),
        dict(id="arenaChampion", base="bgladiator", up="bflameglad",
             en=("Arena Champion", "Arena Champions"), pl=("Mistrz areny", "Mistrzowie areny"),
             set=dict(hitPoints=48, attack=15, defense=13, damage=(11, 13)),
             drop=["threeHeads", "noRetaliation"],
             add={"firstStrike": {"type": "FIRST_STRIKE"},
                  "extraRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="jarl", base="bmammoth", up="bmammothlord",
             en=("Jarl", "Jarls"), pl=("Jarl", "Jarlowie"),
             set=dict(attack=16, defense=15, hitPoints=88, damage=(14, 20)),
             drop=["summons40HP", "resurrects", "castsAmount"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 30}}),
        dict(id="obsidianDragon", base="bsfafnir", up="demonicfafnir",
             en=("Obsidian Dragon", "Obsidian Dragons"),
             pl=("Smok obsydianowy", "Smoki obsydianowe"),
             set=dict(hitPoints=295, defense=25, damage=(34, 49)),
             drop=["castLiquidFlame", "castLiquidFlameStrength", "fireShield", "waterWeaken1",
                   "waterWeaken2"],
             add={"spellImmunity": {"type": "LEVEL_SPELL_IMMUNITY", "val": 3}}),
        dict(id="fallenValkyrie", base="amazonHigh", up="valkyrieHigh",
             en=("Valkyrie of the Slain", "Valkyries of the Slain"),
             pl=("Walkiria poległych", "Walkirie poległych"),
             set=dict(hitPoints=172, damage=(36, 54)),
             drop=["lightningStrike", "castsBless", "casts"],
             add={"drainsLife": life_drain(50)}),
    ],
    # Level 5 has no alternate of ours: the town mod offers the Forest Witch there.
    "ruins": [
        dict(id="tribalWarrior", base="rn_creature_lvl1", up="rn_creature_lvl1_up",
             en=("Tribal Warrior", "Tribal Warriors"),
             pl=("Wojownik plemienny", "Wojownicy plemienni"),
             set=dict(hitPoints=10, speed=6, damage=(2, 3)), drop=["shooter", "penalty"],
             add={"doubleStrike": {"type": "ADDITIONAL_ATTACK", "val": 1}}),
        dict(id="venomCockatrice", base="rn_creature_lvl2", up="rn_creature_lvl2_up",
             en=("Venomous Cockatrice", "Venomous Cockatrices"),
             pl=("Jadowity kuroliszek", "Jadowite kuroliszki"),
             set=dict(hitPoints=13, damage=(2, 5)), drop=["petrify"],
             dropExp=["SPELL_AFTER_ATTACK", "DEATH_STARE"],
             add={"venom": {"type": SPELL_AFTER, "subtype": "spell.poison", "val": 30}}),
        dict(id="greenwoodArcher", base="rn_creature_lvl3", up="rn_creature_lvl3_up",
             en=("Greenwood Archer", "Greenwood Archers"),
             pl=("Łucznik puszczy", "Łucznicy puszczy"),
             set=dict(attack=9, damage=(2, 5), hitPoints=16), drop=["trapper", "openingCastLandmine"],
             add={"noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="ragingKelpie", base="rn_creature_lvl4", up="rn_creature_lvl4_up",
             en=("Raging Kelpie", "Raging Kelpies"), pl=("Rwąca kelpia", "Rwące kelpie"),
             set=dict(speed=8, attack=9, defense=10, damage=(6, 9), hitPoints=33), drop=["slow", "immunity"],
             add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="ravenousWendigo", level=6, base="rn_creature_lvl6", up="rn_creature_lvl6_up",
             en=("Ravenous Wendigo", "Ravenous Wendigos"),
             pl=("Nienasycony wendigo", "Nienasycone wendigo"),
             set=dict(hitPoints=90, attack=18, defense=11, horde=1), drop=["frenzy"],
             add={"drainsLife": life_drain(50)}),
        dict(id="mossColossus", level=7, base="rn_creature_lvl7", up="rn_creature_lvl7_up",
             en=("Mossy Colossus", "Mossy Colossi"), pl=("Omszały kolos", "Omszałe kolosy"),
             set=dict(hitPoints=300, defense=28, damage=(40, 50)),
             drop=["wallCrasher"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
    ],
    "cathedralTOA": [
        dict(id="flagellant", base="peasant", up="conscriptAU",
             en=("Flagellant", "Flagellants"), pl=("Biczownik", "Biczownicy"),
             set=dict(hitPoints=6, attack=4, defense=4, damage=(1, 2)), drop=["generateGold"],
             add={"doubleStrike": {"type": "ADDITIONAL_ATTACK", "val": 1}}),
        dict(id="tormentor", base="torturerAU", up="executionerAU",
             en=("Tormentor", "Tormentors"), pl=("Dręczyciel", "Dręczyciele"),
             set=dict(hitPoints=17), drop=["bloodlust"],
             # advanced Weakness
             add={"sapStrength": {"type": SPELL_AFTER, "subtype": "spell.weakness", "val": 40,
                                  "addInfo": [2, 0]}}),
        dict(id="hereticHunter", base="witchHunterAU", up="undeadSlayerAU",
             en=("Heretic Hunter", "Heretic Hunters"), pl=("Łowca heretyków", "Łowcy heretyków"),
             set=dict(attack=8, damage=(4, 6), hitPoints=18), drop=["hatesDemonic", "hatesUndead"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="threeHeadedChimera", base="earthenChimeraAU", up="fierceChimeraAU",
             en=("Three-Headed Chimera", "Three-Headed Chimeras"),
             pl=("Trójgłowa chimera", "Trójgłowe chimery"),
             # the manticore's voice, as new-towns-balance gives the other two chimeras; the sounds
             # copied from fierceChimeraAU are the royal griffin's
             set=dict(attack=9, hitPoints=48, damage=(7, 10),
                      sound={event: f"MANT{name}.wav" for event, name in
                             (("attack", "ATTK"), ("defend", "DFND"), ("killed", "KILL"),
                              ("move", "MOVE"), ("wince", "WNCE"))}),
             drop=["attackReduction", "earthReduction"],
             add={"threeHeads": {"type": "THREE_HEADED_ATTACK"}}),
        dict(id="exorcist", base="acolyteAU", up="adeptAU",
             en=("Exorcist", "Exorcists"), pl=("Egzorcysta", "Egzorcyści"),
             set=dict(damage=(7, 11), hitPoints=26, growth=3, attack=11),
             drop=["spellLikeAttack", "castPrayer", "prayerPower", "spellpoints"],
             # adeptAU's own missile picture is empty: the spell its shot casts is what is seen
             missile="CPRZEAX.DEF",
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1,
                                 "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="penitentKnight", base="darkPaladinAU", up="darkTemplarAU",
             en=("Penitent Knight", "Penitent Knights"),
             pl=("Rycerz pokutny", "Rycerze pokutni"),
             set=dict(hitPoints=114, defense=19),
             drop=["hatesUndead", "castBless", "blessPower", "castHolyWord", "spellPower",
                   "spellPoints"],
             add={"tireless": {"type": "UNLIMITED_RETALIATIONS"}}),
        dict(id="arbiter", base="avengerAU", up="punisherAU",
             en=("Arbiter", "Arbiters"), pl=("Arbiter", "Arbitrzy"),
             set=dict(hitPoints=235, attack=26, defense=27),
             drop=["castsBlind", "castsConfusion", "castsCurse", "castsDisruptingRay",
                   "castsMisfortune", "castsSlow", "castsSorrow", "castsWeakness", "spellPower"],
             add={"noRetaliation": {"type": "BLOCKS_RETALIATION"}}),
    ],
    "atlantis": [
        dict(id="tritonSkirmisher", base="triton", up="tritonLegionary",
             en=("Triton Skirmisher", "Triton Skirmishers"), pl=("Tryton harcownik", "Trytoni harcownicy"),
             set=dict(speed=6, defense=4), drop=["extraRetaliation"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="tideImpaler", base="harpooner", up="leviathanHunter",
             en=("Tide Impaler", "Tide Impalers"), pl=("Harpunnik przypływu", "Harpunnicy przypływu"),
             set=dict(damage=(2, 4)), drop=["slows"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40},
                  "noDistancePenalty": {"type": "NO_DISTANCE_PENALTY"}}),
        dict(id="stormHippocampus", base="hippocampus", up="warHippocampus",
             en=("Storm Hippocampus", "Storm Hippocampi"), pl=("Hippokamp sztormowy", "Hippokampy sztormowe"),
             set=dict(), drop=["strikeAndReturn"], add={"charge": {"type": "JOUSTING", "val": 5}}),
        dict(id="mirrorPraetorian", base="orichalcumGuard", up="orichalcumPraetorian",
             en=("Mirror Praetorian", "Mirror Praetorians"),
             pl=("Pretorianin zwierciadlany", "Pretorianie zwierciadlani"),
             set=dict(hitPoints=38), drop=["rangedDamageReduction"], add={"mirrorShield": fire_shield(20)}),
        dict(id="stormOracle", base="oracle", up="greatOracle",
             en=("Storm Oracle", "Storm Oracles"), pl=("Wyrocznia sztormów", "Wyrocznie sztormów"),
             set=dict(damage=(8, 10)), drop=["noMeleePenalty", "castsCure", "castsCount", "curePower"],
             add={"doubleShot": {"type": "ADDITIONAL_ATTACK", "val": 1, "effectRange": "ONLY_DISTANCE_FIGHT"}}),
        dict(id="inkKraken", base="kraken", up="deepKraken",
             en=("Ink Kraken", "Ink Krakens"), pl=("Kraken atramentowy", "Krakeny atramentowe"),
             set=dict(hitPoints=93, damage=(16, 22)), drop=["threeHeads"], add={"noRetaliation": {"type": "BLOCKS_RETALIATION"}}),
        dict(id="maelstromLeviathan", base="leviathan", up="ancientLeviathan",
             en=("Maelstrom Leviathan", "Maelstrom Leviathans"), pl=("Lewiatan wiru", "Lewiatany wiru"),
             set=dict(), drop=["breath", "waterImmunity"],
             add={"whirlpool": {"type": "ATTACKS_ALL_ADJACENT"}}),
    ],
    "fairy": [
        dict(id="ftNightFae", base="ftFae1", up="ftFae2",
             en=("Night Faerie", "Night Faeries"), pl=("Wróżka nocy", "Wróżki nocy"),
             set=dict(damage=(1, 2)), drop=["spellAfterAttack", "flowerRingAttack"],
             add={"noRetaliation": {"type": "BLOCKS_RETALIATION"}}),
        dict(id="ftRedCap", base="ftClauricorn1", up="ftClauricorn2",
             en=("Redcap", "Redcaps"), pl=("Krwawy skrzat", "Krwawe skrzaty"),
             set={}, drop=["castsFortune", "castLength", "spellpoints"],
             add={"armorBreaker": {"type": "ENEMY_DEFENCE_REDUCTION", "val": 40}}),
        dict(id="ftDuskStag", base="ftMoonDeer1", up="ftMoonDeer2",
             en=("Dusk Stag", "Dusk Stags"), pl=("Jeleń zmierzchu", "Jelenie zmierzchu"),
             set={}, drop=["castSolarPower"],
             add={"jousting": {"type": "JOUSTING", "val": 4}}),
        dict(id="ftStormSylph", base="ftSylph1", up="ftSylph2",
             en=("Storm Sylph", "Storm Sylphs"), pl=("Sylfa burzowa", "Sylfy burzowe"),
             set={}, drop=["noRetaliation"],
             add={"thunderOnAttack": {"type": "SPELL_AFTER_ATTACK", "subtype": "thunderbolt", "val": 20},
                  "thunderStrength": {"type": "SPECIFIC_SPELL_POWER", "subtype": "thunderbolt", "val": 15}}),
        dict(id="ftThornSeer", base="ftSibyl1", up="ftSibyl2",
             en=("Thorn Seer", "Thorn Seers"), pl=("Wieszczka cierni", "Wieszczki cierni"),
             set=dict(hitPoints=43), drop=["castsStoneSkin", "castsBless", "castsSheild"],
             add={"castsCurse": {"type": "ENCHANTER", "subtype": "core:curse", "val": 3, "addInfo": 3,
                                 "description": "{Enchanter}\nEvery 3 rounds casts mass Curse or "
                                                "Weakness on the enemies."},
                  "castsWeakness": {"type": "ENCHANTER", "subtype": "core:weakness", "val": 3, "addInfo": 3,
                                    "hidden": True}}),
        dict(id="ftThornQueen", base="ftNobleSprite1", up="ftNobleSprite2",
             en=("Thorn Queen", "Thorn Queens"), pl=("Królowa cierni", "Królowe cierni"),
             set={}, drop=["castsAmount", "enchant", "spellpower", "canCast", "spellResistAura"],
             add={"fireShield": fire_shield(20), "secondRetaliation": {"type": "ADDITIONAL_RETALIATION", "val": 1}}),
        dict(id="ftDuskAurora", base="ftIris1", up="ftIris2",
             en=("Evening Glow", "Evening Glows"), pl=("Zorza wieczorna", "Zorze wieczorne"),
             set=dict(hitPoints=230), drop=["resurrection40hp", "resurrects", "spellpoints"],
             add={"drain": life_drain(20)}),
    ],
}

# Towns read through their own mod.json: faction -> mod id.
# A dotted id names a submod: Preserve, Highlands and Ruins keep each edition of the town in one.
MOD_TOWNS = {"abyss": "abyss-town", "courtyard": "courtyard", "preserve": "preserve-town.modern",
             "forge": "forge", "highlands": "highlands-town.04modern",
             "ruins": "ruins-town.04modern", "fairy": "fairy-town.04modern",
             "cathedralTOA": "tears-of-ashan.toa-cathedral-town",
             "atlantis": "atlantyda-town"}

# Editions whose pictures are in the parent mod, for all of its editions together.
PICTURES_IN_PARENT = {"ruins-town.04modern", "fairy-town.04modern"}

# Mods that change the upgrades the alternates are copied from: each alternate takes the same changes,
# before the Tears of Ashan rebalance, as the game applies them.
PATCHES = {
    "factory": ["hota.gameBalance.creatures", "hota.factory.Bonuses icons"],
    "ruins": ["ruins-town.04modern.bonusicons"],
    "cathedralTOA": ["tears-of-ashan.toa-ashan-sounds.toa-cathedral-compatibility-sounds"],
    "atlantis": [f"{REFORGED}.atlantis"],
}
# the mods with the pictures and sounds those changes name: a mod sees only its hard dependencies
# (alt-factory and alt-bulwark list their own below)
PATCH_FILES = {"ruins": ["ruins-town.05bonusicons"], "cathedralTOA": ["tears-of-ashan.toa-ashan-sounds"]}

# HotA keeps the stack experience of a town's creatures apart, in one file beside them
STACK_EXPERIENCE_FILES = {"factory": "stackExperience.json", "bulwark": "stackexp.json"}

# horde building number -> level of the creature whose growth it raises
HORDE_LEVEL = {"factory": {1: 3}, "bulwark": {1: 6}, "asylum": {1: 1, 2: 4}}

# conflicts: the separate mods with the same units that were built before antagarich-reforged, and the mods
# that replace the same creatures of a town. softDepends: the mods that change the same value, so ours wins
OUTPUTS = [
    dict(id="alt-factory", prefix="altfb", factions=["factory"],
         name="Factory alternate upgrades",
         description="A second upgrade for every Factory creature (recoloured, with a new element).",
         pl_name="Alternatywne ulepszenia Fabryki",
         pl_description="Drugie ulepszenie każdej jednostki Fabryki (przekolorowane, z nowym elementem).",
         # hota: pirate projectile; vcmi-extras icons and wasteland: the Tears of Ashan
         # wasteland movement ability copied from the Factory creatures; hota.factory.bonuses
         # icons: the ability icons of the Factory creatures.
         depends=["tears-of-ashan", "hota", "hota.factory", "hota.wastelandterrain",
                  "vcmi-extras.bonusicons.bonus icons", "hota.factory.bonuses icons"],
         conflicts=["alt-factory-bulwark"]),
    dict(id="alt-bulwark", prefix="altfb", factions=["bulwark"],
         name="Bulwark alternate upgrades",
         description="A second upgrade for every Bulwark creature (recoloured, with a new element).",
         pl_name="Alternatywne ulepszenia Warowni",
         pl_description="Drugie ulepszenie każdej jednostki Warowni (przekolorowane, z nowym elementem).",
         # new-old-spells-plus: the deepFreeze immunity copied from the Tears of Ashan rebalance
         depends=["tears-of-ashan", "hota.bulwark", "new-old-spells-plus"],
         # toa-dwarven-bulwark replaces the creatures of the Bulwark and has a dwellingUp2Lvl2 of its own
         conflicts=["alt-factory-bulwark", "tears-of-ashan.toa-dwarven-bulwark"]),
    dict(id="alt-asylum", prefix="altas", factions=["asylum"],
         name="Asylum alternate upgrades",
         description="A second upgrade for every Asylum creature (recoloured, with a new element).",
         pl_name="Alternatywne ulepszenia Azylu",
         pl_description="Drugie ulepszenie każdej jednostki Azylu (przekolorowane, z nowym elementem).",
         # tears-of-ashan: the empty town-screen animation of the new dwellings.
         depends=["tears-of-ashan", "asylum-town"],
         conflicts=["alt-asylum"]),
] + [
    dict(id=f"alt-{en.lower()}", prefix=prefix, factions=[faction],
         name=f"{en} alternate upgrades",
         description=f"A second upgrade for the {en} creatures ({look}).",
         pl_name=f"Alternatywne ulepszenia: {pl}",
         pl_description=f"Drugie ulepszenie jednostek zamku {pl} ({pl_look}).",
         # a submod sees the files of its parent mod, a mod that depends on it does not
        depends=["tears-of-ashan", MOD_TOWNS[faction]]
        + ([MOD_TOWNS[faction].split(".")[0]] if faction in ("preserve", "highlands", "ruins", "fairy") else [])
        + PATCH_FILES.get(faction, []),
         # it changes the upgrades of the Peasant, whose upgrade is the first unit of the Cathedral
         softDepends=["an-expansion.neutral-upgrade"] if faction == "cathedralTOA" else [],
         conflicts=[f"alt-{en.lower()}"])
    for faction, prefix, en, pl in (("abyss", "altab", "Abyss", "Głębia"),
                                    ("courtyard", "altco", "Courtyard", "Dwór"),
                                    ("preserve", "altpr", "Preserve", "Rezerwat"),
                                    ("forge", "altfo", "Forge", "Kuźnia"),
                                    ("highlands", "althi", "Highlands", "Gród Run"),
                                    ("ruins", "altru", "Ruins", "Ruiny"),
                                    ("cathedralTOA", "altca", "Cathedral", "Katedra"),
                                    ("atlantis", "altat", "Atlantis", "Atlantyda"),
                                    ("fairy", "altfa", "Fairy", "Wróżkolandia"))
    for look, pl_look in [("recoloured, with a new element", "przekolorowane, z nowym elementem")
                          if {a["id"] for a in ALTS[faction]} <= altart.UNITS
                          else ("recoloured", "przekolorowane")]
]


def output_of(faction):
    return next(o for o in OUTPUTS if faction in o["factions"])


def owner_of(faction):
    """Id of the mod that defines the faction and its creatures."""
    if faction in MOD_TOWNS:
        return MOD_TOWNS[faction]
    return "asylum-town" if faction == "asylum" else f"hota.{faction}"


def config_folder(faction):
    if faction == "asylum" or faction in MOD_TOWNS:
        return faction
    return f"hota/{faction}"


def upgraded_creature(faction, archive, creature):
    if faction in MOD_TOWNS:
        return mod_source(faction)["creatures"][creature]
    folder = f"config/{config_folder(faction)}/creatures"
    unit = loads(archive.read(f"{folder}/{creature}.json"))[creature]
    if faction in STACK_EXPERIENCE_FILES:
        experience = loads(archive.read(f"{folder}/{STACK_EXPERIENCE_FILES[faction]}"))
        merge(unit, experience.get(creature, {}))
    return unit


def creature_patches(faction):
    """The creature files of the mods in PATCHES, one dict for each file."""
    files = []
    for mod_id in PATCHES.get(faction, []):
        archive = content_of(mod_id)
        for ref in loads((mod_dir(mod_id) / "mod.json").read_bytes())["creatures"]:
            files.append(loads(archive.read(ref if archive.has(ref) else f"{ref}.json")))
    return files


def mod_dir(mod_id):
    path, *submods = mod_id.split(".")
    path = MODS / path
    for name in submods:
        # Preserve and Highlands keep their submods in "Mods", Tears of Ashan and Ruins in "mods"
        path = path / ("Mods" if (path / "Mods").is_dir() else "mods") / name
    return path


def content_of(mod_id):
    """A mod ships its files as content.zip or as a content folder."""
    root = mod_dir(mod_id)
    folder = root / "Content" if (root / "Content").is_dir() else root / "content"
    content = Archive(root / "content.zip") if (root / "content.zip").exists() else Folder(folder)
    if mod_id in PICTURES_IN_PARENT:
        return Layers(content, content_of(mod_id.rsplit(".", 1)[0]))
    return content


def town_archive(faction):
    if faction == "asylum":
        return content_of("asylum-town")
    if faction in MOD_TOWNS:
        return mod_source(faction)["archive"]
    return Archive(MODS / f"hota/mods/{faction}/content.zip")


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


class Folder(Archive):
    """An unpacked mod: the same lookups as Archive, on a directory."""

    def __init__(self, path):
        self.root = path
        self.names = {p.relative_to(path).as_posix().lower(): p.relative_to(path).as_posix()
                      for p in sorted(path.rglob("*")) if p.is_file()}

    def read(self, name):
        return (self.root / self.names[name.lower()]).read_bytes()


class Layers(Archive):
    """Two archives read as one; a file that both have comes from the first."""

    def __init__(self, first, second):
        self.layers = first, second
        self.names = {**second.names, **first.names}

    def read(self, name):
        return next(layer for layer in self.layers if layer.has(name)).read(name)


@functools.lru_cache(maxsize=None)
def mod_source(faction):
    """The mod's info, content, creatures merged over all its creature files, and town block."""
    info = loads((mod_dir(MOD_TOWNS[faction]) / "mod.json").read_bytes())
    archive = content_of(MOD_TOWNS[faction])

    def read(ref):
        name = ref if archive.has(ref) else f"{ref}.json"
        return loads(archive.read(name))

    creatures, town = {}, {}
    for ref in info["creatures"]:
        for cid, data in read(ref).items():
            merge(creatures, {cid.split(":")[-1]: data})
    for ref in info["factions"]:
        merge(town, read(ref))
    block = next(v["town"] for v in town.values() if "town" in v)
    return dict(info=info, archive=archive, read=read, creatures=creatures, town=block)


def horde_levels(faction):
    if faction not in MOD_TOWNS:
        return HORDE_LEVEL[faction]
    town = mod_source(faction)["town"]
    # A horde building without an "Upgr" form already covers every upgrade of its level.
    return {n: level + 1 for n, level in enumerate(town.get("horde", []), start=1)
            if level >= 0 and f"horde{n}Upgr" in town["buildings"]}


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


# The town's own upgrades that get new pictures, with the name altart and PAINT know them by. The new mod changes the
# pictures of the town's creature, which stays the same otherwise.
REDRAWN = {"highlands": {"bflameglad": "flameGladiator"},
           "asylum": {"sadphanton": "apparition", "sorrowphanton": "willOWisp"}}

# units whose map picture is made from another creature of the town: their own is hidden by fire
ON_MAP_AS = {"flameGladiator": "bgladiator", "arenaChampion": "bgladiator"}

# Towns whose portraits have a frame in the picture. Their icons are cut from the battle figures, see age_folder().
FRAMED_PORTRAITS = {"atlantis"}

# Only the listed materials change; skin, wood, horns and highlights keep their colours.
PAINT = {
    # red vest -> forest green
    "halflingSharpshooter": [paint(hue=5, width=7, sat=(0.66, 1), val=(0.4, 1), to=115, s=0.75, v=0.92)],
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
    "warRam": [paint(hue=208, width=30, sat=(0.05, 1), to=27, set_s=0.5, v=0.66, alpha=0.95),
               paint(sat=(0, 0.12), val=(0.4, 1), to=27, set_s=0.36, v=0.72)],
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
                      paint(hue=24, width=17, sat=(0.3, 1), val=(0, 0.88), s=0.45, v=0.66)],
    # bronze -> frosted steel
    "glacierJotunn": [paint(hue=28, width=19, sat=(0.22, 1), to=208, s=0.42, v=1.05,
                            alpha=0.92)],

    # grey plate -> old bronze, black cloak -> oxblood
    "nightWarden": [paint(sat=(0, 0.22), val=(0.34, 1), to=36, set_s=0.5, alpha=0.85),
                    paint(sat=(0, 0.3), val=(0.07, 0.3), to=356, set_s=0.55, alpha=0.75)],
    # violet and dark cloth -> poison green, red daggers -> acid green
    "venomDancer": [paint(hue=295, width=45, sat=(0.15, 1), to=125, s=0.9),
                    paint(hue=5, width=12, sat=(0.55, 1), val=(0.35, 1), to=88, s=0.95),
                    paint(sat=(0, 0.45), val=(0.07, 0.28), to=130, set_s=0.45, alpha=0.7)],
    # violet cloak -> teal
    "rendingHunter": [paint(hue=298, width=38, sat=(0.25, 1), to=178, s=0.95)],
    # silver plate -> gold, violet cape -> crimson
    "oathCrusader": [paint(sat=(0, 0.24), val=(0.3, 1), to=42, set_s=0.55, alpha=0.8),
                     paint(hue=298, width=40, sat=(0.25, 1), to=356, s=0.95)],
    # pink mane -> fire, brown coat -> charcoal
    "dreadMare": [paint(hue=325, width=38, sat=(0.3, 1), to=17, s=1.2, v=1.35),
                  paint(hue=26, width=20, sat=(0.08, 0.6), val=(0, 0.6), s=0.4, v=0.68)],
    # violet wings -> deep blue, gold trim -> silver
    "starWalker": [paint(hue=272, width=40, sat=(0.25, 1), to=212, s=0.95, v=1.08),
                   paint(hue=42, width=16, sat=(0.35, 1), val=(0.3, 1), to=200, s=0.18, v=1.1)],

    # blue and magenta -> rust red
    "razorOrnia": [paint(hue=245, width=45, sat=(0.2, 1), to=8, s=0.95),
                   paint(hue=312, width=25, sat=(0.3, 1), to=35, s=1.0)],
    # blue shell -> jade, pink claws -> orange
    "bulwarkCrab": [paint(hue=225, width=35, sat=(0.15, 1), to=152, s=0.85),
                    paint(hue=312, width=28, sat=(0.3, 1), to=28, s=1.0)],
    # violet -> golden orange
    "lanceSeahorse": [paint(hue=270, width=45, sat=(0.12, 1), to=34, s=1.3)],
    # blue -> toxic green
    "venomAurelia": [paint(hue=215, width=40, sat=(0.2, 1), to=105, s=0.9)],
    # blue skin -> crimson, orange shell -> bone
    "bloodOctopus": [paint(hue=248, width=42, sat=(0.15, 1), to=355, s=1.05),
                     paint(hue=28, width=20, sat=(0.3, 1), to=40, s=0.35, v=1.05)],
    # teal and green scales -> violet
    "yuanTiGuardian": [paint(hue=150, width=65, sat=(0.15, 1), to=275, s=0.85)],
    # red and orange -> deep violet, teal head -> gold
    "trenchWorm": [paint(hue=8, width=26, sat=(0.3, 1), to=280, s=0.9),
                   paint(hue=188, width=18, sat=(0.3, 1), to=45, s=0.9)],

    # black stone -> midnight blue, gold trim -> silver
    "heartPiercer": [paint(sat=(0, 0.35), val=(0.05, 0.42), to=250, set_s=0.6, alpha=0.8),
                     paint(hue=44, width=14, sat=(0.45, 1), val=(0.3, 1), to=200, s=0.15, v=1.1)],
    # gold -> iron
    "ironHomunculus": [paint(hue=36, width=18, sat=(0.3, 1), to=215, s=0.16, v=0.92)],
    # bronze -> embers
    "flameSalamander": [paint(hue=34, width=18, sat=(0.3, 1), to=8, s=1.1, v=1.1)],
    # dark coat -> forest green
    "royalSharpshooter": [paint(hue=350, width=22, sat=(0.2, 1), val=(0.05, 0.45), to=130,
                                s=0.85, v=1.15)],
    # green leaves -> autumn red
    "thornMandrake": [paint(hue=72, width=28, sat=(0.3, 1), to=18, s=0.95)],
    # red hide -> dusk blue
    "duskJabberwock": [paint(hue=8, width=18, sat=(0.3, 1), to=235, s=0.75, v=1.05)],

    # altart.repaint paints these two by region
    "gnomeSlinger": [],
    "sabretooth": [],
    # grey fur -> russet
    "packWolf": [paint(sat=(0, 0.22), val=(0.08, 0.8), to=22, set_s=0.55, v=0.9, alpha=0.85)],
    # pink petals -> ice blue
    "thornWaspwort": [paint(hue=336, width=30, sat=(0.2, 1), to=205, s=1.1, v=1.05)],
    # gold chitin -> crimson
    "hunterMantis": [paint(hue=54, width=20, sat=(0.45, 1), to=358, s=0.82, v=0.74)],
    # olive and gold robe -> deep blue, hair stays
    "groveArcher": [paint(hue=62, width=36, sat=(0.2, 1), val=(0.05, 0.62), to=222, set_s=0.5, shift=0.15,
                          v=0.95)],
    # gold scales -> emerald
    "emeraldDragon": [paint(hue=44, width=20, sat=(0.3, 1), to=154, s=1.08, v=0.46),
                      paint(hue=70, width=40, sat=(0.1, 1), val=(0.3, 1), to=158, s=1.3, v=0.8)],

    # red marks -> blue, black plate -> dark bronze
    "towerShield": [paint(hue=6, width=16, sat=(0.45, 1), to=210, s=0.95, v=1.2),
                    paint(sat=(0, 0.25), val=(0.07, 0.4), to=34, set_s=0.55, v=1.1, alpha=0.8)],
    # brown clothes -> steel blue
    "forgeSniper": [paint(hue=36, width=16, sat=(0.3, 1), val=(0.08, 0.75), to=212, s=0.7)],
    # dried-blood hide -> violet, green sac -> scarlet
    "bloodSucker": [paint(hue=358, width=20, sat=(0.3, 1), val=(0.05, 0.75), to=285, s=0.9),
                    paint(hue=95, width=35, sat=(0.3, 1), to=2, s=1.1)],
    # green armour -> crimson
    "siegeBombardier": [paint(hue=100, width=35, sat=(0.2, 1), to=4, s=1.1, v=0.8)],
    # steel -> brass
    "assaultKnight": [paint(sat=(0, 0.22), val=(0.22, 0.92), to=40, set_s=0.6, alpha=0.8)],
    # red flesh -> cobalt
    "bulwarkMachine": [paint(hue=8, width=20, sat=(0.3, 1), to=218, s=0.9)],

    # red cloth -> deep blue, steel plate -> bronze
    "runeAxeman": [paint(hue=355, width=14, sat=(0.45, 1), to=218, s=0.95, v=1.15),
                   paint(sat=(0, 0.2), val=(0.34, 0.9), to=30, set_s=0.55, alpha=0.85)],
    # red beard -> white, dark steel -> sea green
    "whaler": [paint(hue=18, width=12, sat=(0.66, 1), to=40, s=0.12, v=1.45),
               paint(sat=(0, 0.22), val=(0.16, 0.75), to=178, set_s=0.5, alpha=0.85)],
    # red beard -> fair, red-brown trousers -> slate blue
    "huskarl": [paint(hue=0, width=10, sat=(0.74, 1), val=(0.31, 1), to=33, s=0.72, v=1.45),
                paint(hue=7, width=11, sat=(0.6, 1), val=(0.04, 0.3), to=214, s=0.5, v=1.6)],
    # orange plumage -> bright flame orange, grey feathers -> charcoal; the id stays, saved games hold it
    "nightFalcon": [paint(hue=24, width=18, sat=(0.4, 1), to=18, v=1.25),
                    paint(sat=(0, 0.25), val=(0.1, 0.8), to=15, set_s=0.22, v=0.55)],
    # both made from the town's plain Gladiator: brown steel -> dark red, red rim of the shield -> bronze
    "flameGladiator": [paint(hue=2, width=14, sat=(0.62, 1), val=(0.15, 1), to=35, s=0.85, v=1.75),
                       paint(hue=12, width=34, sat=(0.06, 0.5), val=(0.04, 1), to=2, set_s=0.74, v=0.55)],
    # brown steel -> blued steel, red rim of the shield -> gold
    "arenaChampion": [paint(hue=2, width=14, sat=(0.62, 1), val=(0.15, 1), to=43, s=0.85, v=2.1),
                      paint(hue=12, width=34, sat=(0.06, 0.5), val=(0.04, 1), to=216, set_s=0.3, v=0.9)],
    # blue cloth -> moss green
    "jarl": [paint(hue=212, width=26, sat=(0.3, 1), to=104, s=0.62, v=0.85)],
    # lava -> cold cyan, slate scales -> black
    "obsidianDragon": [paint(hue=24, width=28, sat=(0.45, 1), val=(0.3, 1), to=186, s=0.95),
                       paint(hue=260, width=45, sat=(0.08, 0.5), s=0.7, v=0.62)],
    # gold plate -> blackened steel, red cloak -> violet
    "fallenValkyrie": [paint(hue=43, width=13, sat=(0.58, 1), val=(0.2, 1), to=230, s=0.18,
                             v=0.6),
                       paint(hue=5, width=13, sat=(0.55, 1), to=278, s=0.9)],

    # green moss -> red war paint, ginger beard -> black
    "tribalWarrior": [paint(hue=95, width=40, sat=(0.35, 1), to=2, s=1.1),
                      paint(hue=32, width=11, sat=(0.76, 1), s=0.25, v=0.45)],
    # teal scales -> poison violet, red crest -> acid green
    "venomCockatrice": [paint(hue=172, width=38, sat=(0.5, 1), to=285, s=0.6),       # full violet shines like neon
                        paint(hue=172, width=38, sat=(0.18, 0.5), to=285, s=1.1),
                        paint(hue=12, width=14, sat=(0.45, 1), to=95, s=0.95)],
    # olive robe -> russet
    "greenwoodArcher": [paint(hue=82, width=36, sat=(0.08, 1), val=(0.08, 0.85), to=12, s=2.0,
                              v=0.95)],
    # pale blue hide -> dark navy, olive mane -> foam white
    "ragingKelpie": [paint(hue=192, width=30, sat=(0.18, 1), to=228, s=1.2, v=0.6),
                     paint(hue=70, width=30, sat=(0.08, 1), to=190, s=0.18, v=1.55)],
    # grey-tan hide -> dried blood, antlers stay
    "ravenousWendigo": [paint(sat=(0, 0.3), val=(0.1, 0.66), to=356, set_s=0.62, v=0.85,
                              alpha=0.9)],
    # bare grey rock -> moss, blue crystals -> amber
    "mossColossus": [paint(hue=192, width=30, sat=(0.3, 1), to=36, s=1.2, v=1.05),
                     paint(sat=(0, 0.26), val=(0.16, 0.86), to=92, set_s=0.48, v=0.86,
                           alpha=0.9)],

    # not in ALTS: altart.hound. red cloth -> ivory, grey dog and leather -> black
    "inquisitionHound": [paint(hue=358, width=7, sat=(0.62, 1), val=(0.05, 0.86), to=40, s=0.2, v=2.7),
                         paint(sat=(0, 0.42), val=(0.06, 0.62), to=228, set_s=0.13, v=0.74)],
    # red tunic -> undyed sackcloth
    "flagellant": [paint(hue=356, width=13, sat=(0.55, 1), to=40, s=0.18, v=1.5)],
    # red cloth -> violet, steel -> old bronze
    "tormentor": [paint(hue=10, width=15, sat=(0.55, 1), to=282, s=0.85),
                  paint(sat=(0, 0.18), val=(0.4, 0.92), to=36, set_s=0.55, alpha=0.85)],
    # black coat -> brown leather, red trim -> green
    "hereticHunter": [paint(hue=355, width=14, sat=(0.5, 1), to=128, s=0.85, v=1.3),
                      paint(sat=(0, 0.3), val=(0.07, 0.34), to=28, set_s=0.6, v=1.25,
                            alpha=0.85)],
    # red spines and veins -> gold, blue hide -> dark green
    "threeHeadedChimera": [paint(hue=358, width=16, sat=(0.45, 1), to=42, s=1.0, v=1.6),
                           paint(hue=225, width=40, sat=(0.15, 1), to=150, s=0.8, v=1.45)],
    # dark red robe -> deep blue
    "exorcist": [paint(hue=2, width=10, sat=(0.45, 1), val=(0.05, 0.62), to=222, s=0.85,
                       v=1.25)],
    # red cloak and shield -> sackcloth, black plate -> tarnished bronze
    "penitentKnight": [paint(hue=356, width=14, sat=(0.45, 1), to=34, s=0.35, v=1.6),
                       paint(sat=(0, 0.3), val=(0.08, 0.6), to=36, set_s=0.5, v=1.25,
                             alpha=0.85)],
    # grey shroud and brown wings -> ivory and gold
    "arbiter": [paint(sat=(0, 0.42), val=(0.14, 0.9), to=44, set_s=0.42, v=1.55, alpha=0.9)],

    # teal cloth and crest -> coral red, gold armour stays
    "tritonSkirmisher": [paint(hue=188, width=34, sat=(0.25, 1), to=8, s=1.05, v=1.05)],
    # teal coat -> deep violet
    "tideImpaler": [paint(hue=188, width=40, sat=(0.2, 1), to=278, s=1.0, v=1.05)],
    # teal scales -> storm violet, gold armour -> silver
    "stormHippocampus": [paint(hue=190, width=45, sat=(0.18, 1), to=262, s=0.95),
                         paint(hue=40, width=20, sat=(0.3, 1), to=215, s=0.16, v=1.08)],
    # red cape and plume -> deep blue, gold -> silver
    "mirrorPraetorian": [paint(hue=358, width=16, sat=(0.35, 1), to=222, s=0.95, v=1.1),
                         paint(hue=40, width=20, sat=(0.3, 1), to=205, s=0.14, v=1.08)],
    # teal -> violet, gold -> silver, the face stays
    "stormOracle": [paint(hue=188, width=40, sat=(0.2, 1), to=280, s=1.1),
                    paint(hue=43, width=8, sat=(0.6, 1), to=210, s=0.2, v=1.05)],
    # violet and red hide -> ink black with a blue sheen
    "inkKraken": [paint(hue=320, width=60, sat=(0.2, 1), to=228, s=0.75, v=0.55)],
    # blue scales -> sea green, gold stays
    "maelstromLeviathan": [paint(hue=212, width=36, sat=(0.2, 1), to=140, s=0.95)],
    # orange wings -> silver, green dress -> black violet, pink flower -> pale blue
    "ftNightFae": [paint(hue=33, width=17, sat=(0.62, 1), val=(0.3, 1), to=236, set_s=0.28),
                   paint(hue=42, width=9, sat=(0.15, 0.62), val=(0.75, 1), to=236, set_s=0.2, v=0.95),
                   paint(hue=66, width=24, sat=(0.35, 1), to=255, set_s=0.36, v=0.3),
                   paint(hue=300, width=25, sat=(0.5, 1), to=215, s=0.25)],
    # red beard -> grizzled, green coat -> charcoal, the green light of his cane -> blood red; altart.fairy paints the cap
    "ftRedCap": [paint(hue=14, width=9, sat=(0.68, 1), val=(0.3, 1), to=30, set_s=0.12, v=0.95),
                 paint(hue=90, width=30, sat=(0.72, 1), val=(0.62, 1), to=6, s=0.88, v=0.36),
                 paint(hue=115, width=45, sat=(0.15, 1), to=24, set_s=0.3, v=0.72)],
    # altart.fairy paints these two all over
    "ftDuskStag": [],
    "ftStormSylph": [],
    # gold and plum dress -> dark green
    "ftThornSeer": [paint(hue=38, width=14, sat=(0.72, 1), to=150, set_s=0.5, v=0.55),
                    paint(hue=47, width=5, sat=(0.45, 1), val=(0.5, 1), to=150, set_s=0.35, v=0.6)],
    # white horse -> black, rainbow train -> crimson; altart.fairy paints the dress
    "ftThornQueen": [paint(sat=(0, 0.22), val=(0, 0.87), to=250, set_s=0.16, v=0.38),
                     paint(hue=90, width=32, sat=(0.2, 1), val=(0.55, 1), to=350, shift=0.1, s=1.3, v=0.6),
                     paint(hue=210, width=90, sat=(0.2, 1), to=350, shift=0.1, s=1.1, v=0.6)],
    # blue -> violet, pink -> ember, green -> gold; altart.fairy paints the dress from peach to violet
    "ftDuskAurora": [paint(hue=205, width=40, sat=(0.1, 1), to=285, s=0.62, v=0.62),
                     paint(hue=320, width=30, sat=(0.1, 1), to=18, s=1.6, v=0.8),
                     paint(hue=120, width=40, sat=(0.2, 1), to=36, s=0.9, v=0.8)],
}

# Portraits whose scenery differs from their town's have the creature outlined by hand (58x64
# pixels). The small icons sit on a transparent background and need no outline.
OUTLINE = {
    "duskJabberwock": [[(0, 21), (3, 16), (9, 12), (13, 11), (12, 15), (9, 21), (6, 30), (3, 38), (3, 46), (0, 46)],
                       [(0, 64), (0, 46), (17, 46), (20, 40), (20, 22), (17, 12), (17, 0), (19, 0), (20, 6),
                        (24, 13), (28, 13), (32, 11), (32, 5), (34, 0), (36, 3), (39, 8), (39, 14), (46, 12),
                        (49, 12), (48, 16), (50, 27), (53, 33), (55, 46), (56, 64)]],
    "razorOrnia": [(0, 29), (14, 26), (17, 22), (22, 16), (17, 13), (19, 5), (23, 3), (36, 3), (42, 9), (42, 18), (33, 18),
                   (33, 25), (58, 25), (58, 55), (50, 52), (44, 46), (38, 43), (37, 54), (42, 62), (34, 64), (11, 64),
                   (17, 52), (10, 44), (0, 51)],
    "royalSharpshooter": [(20, 4), (35, 4), (38, 14), (40, 20), (44, 21), (45, 26), (52, 32), (53, 64), (21, 64), (23, 55),
                          (23, 41), (17, 41), (16, 27), (23, 27), (23, 18), (21, 12)],
    "runeAxeman": [(19, 2), (25, 6), (31, 1), (39, 3), (40, 14), (40, 22), (50, 24), (57, 34),
                   (56, 50), (52, 64), (6, 64), (1, 48), (3, 32), (10, 25), (19, 22), (19, 10)],
    "nightFalcon": [(0, 0), (38, 0), (53, 4), (58, 15), (49, 20), (43, 25), (46, 40), (41, 64),
                    (0, 64)],
}
KEY_COLOR = (0, 255, 255)  # VCMI draws exactly this colour as transparent in images without alpha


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


def town_portraits(faction):
    """The portraits of all creatures of a town mod."""
    source = mod_source(faction)
    archive, images = source["archive"], []
    for line in source["town"]["creatures"]:
        for cid in line:
            ref = source["creatures"][cid.split(":")[-1]]["graphics"]["iconLarge"]
            stem = re.sub(r"\.(png|bmp)$", "", ref, flags=re.I)
            name = next(n for n in (f"{root}/{stem}{ext}" for root in ("sprites", "data")
                                    for ext in (".png", ".bmp")) if archive.has(n))
            images.append(Image.open(io.BytesIO(archive.read(name))).convert("RGB"))
    return images


def mod_portrait_background(faction):
    """The same for a town mod: the most common colour of each pixel over the large portraits of
    all its creatures, or the median where no two agree."""
    images = town_portraits(faction)
    size = images[0].size
    columns = zip(*(list(i.getdata()) for i in images if i.size == size))
    out = Image.new("RGB", size)

    def scenery(pixel):
        colour, count = collections.Counter(pixel).most_common(1)[0]
        return colour if count > 1 else tuple(sorted(c)[len(c) // 2] for c in zip(*pixel))

    out.putdata([scenery(pixel) for pixel in columns])
    return out


def portrait_scenery(faction):
    """The scenery of a town's portraits without any unit, from all the files in their folder."""
    archive = town_archive(faction)
    ref = upgraded_creature(faction, archive, ALTS[faction][0]["up"])["graphics"]["iconLarge"]
    folder = f"/{ref.lower().rsplit('/', 1)[0]}/"
    return altart.portraits4.scenery_of([
        Image.open(io.BytesIO(archive.read(name))) for name in sorted(archive.names)
        if folder in f"/{name}" and name.endswith((".png", ".bmp"))])


def recolor_icon(data, materials, background, outline=None):
    """Repaint the creature on a portrait and leave the town scenery alone."""
    source = Image.open(io.BytesIO(data))
    # The game keys cyan out of paletted images too; the town mods ship such portraits.
    keyed = source.mode in ("RGB", "P")
    image = source.convert("RGBA")
    pixels = list(image.getdata())
    clear = [keyed and p[:3] == KEY_COLOR for p in pixels]
    figure = Image.new("L", image.size, 255)
    if outline and image.size == (58, 64):
        figure = Image.new("L", image.size, 0)
        for area in outline if isinstance(outline[0], list) else [outline]:
            ImageDraw.Draw(figure).polygon(area, fill=255)
        figure = figure.filter(ImageFilter.GaussianBlur(0.8))
    elif not any(clear) and background and background.size == image.size:
        diff = ImageChops.difference(image.convert("RGB"), background)
        figure.putdata([255 if max(p) > 10 else 0 for p in diff.getdata()])
        # close the holes where the creature has the colour of the scenery
        figure = figure.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
        figure = figure.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    painted = image.copy()
    painted.putdata([(*repaint(r, g, b, materials), a) for r, g, b, a in pixels])
    result = Image.composite(painted, image, figure)
    if any(clear):
        result.putdata([(0, 0, 0, 0) if c else p for c, p in zip(clear, result.getdata())])
    return save_png(result)


def game_archive(name):
    """Path of an archive of the game, such as H3sprite.lod."""
    data = MODS.parent / "Data"
    path = next((p for p in data.glob("*") if p.name.lower() == name.lower()), None)
    if not path:
        sys.exit(f"{data}/{name} not found: the pictures built here use parts of it")
    return path


@functools.lru_cache(maxsize=None)
def altart_town(faction):
    """What altart needs of the town and of the game: their pictures, for the parts it cuts out."""
    altart.setup(game_archive("H3sprite.lod"))
    scenery = (portrait_scenery if ALTS[faction][0]["id"] in altart.OWN_SCENERY
               else mod_portrait_background)
    return altart.Town(town_archive(faction).read, functools.partial(battle_def, faction),
                       scenery(faction))


def battle_def(faction, unit):
    """The battle sprite as the town mod has it. unit: a creature of the town, or the alternate made from one."""
    archive = town_archive(faction)
    creature = upgraded_creature(faction, archive, original_of(faction, unit))
    stem = re.sub(r"\.def$", "", creature["graphics"]["animation"], flags=re.I)
    return archive.read(f"sprites/{stem}.def")


def original_of(faction, unit):
    made_from = {alt["id"]: alt["up"] for alt in ALTS[faction]}
    made_from.update((new, old) for old, new in REDRAWN.get(faction, {}).items())
    return made_from.get(unit, unit)


@functools.lru_cache(maxsize=None)
def altart_sprite(faction, alt_id):
    """The repainted battle sprite with the added element."""
    town = altart_town(faction)
    data = altart.cleaned(alt_id, battle_def(faction, alt_id), town)
    return altart.sprite(alt_id, data, recolor_def(data, PAINT[alt_id]), town)


@functools.lru_cache(maxsize=None)
def altart_icons(faction, alt_id):
    """The large and the small portrait with the added element. The small one is made from the large one or, as the
    Highlands mod does it, cut out of the battle sprite."""
    archive = town_archive(faction)
    creature = upgraded_creature(faction, archive, original_of(faction, alt_id))
    stem = re.sub(r"\.(png|bmp)$", "", creature["graphics"]["iconLarge"], flags=re.I)
    data = archive.read(next(n for n in (f"{root}/{stem}{ext}" for root in ("sprites", "data")
                                         for ext in (".png", ".bmp")) if archive.has(n)))
    town = altart_town(faction)
    if alt_id in altart.OWN_SCENERY:
        painted = recolor_frame(save_png(Image.open(io.BytesIO(data)).convert("RGB")), PAINT[alt_id])
    else:
        painted = recolor_icon(data, PAINT[alt_id], town.scenery, OUTLINE.get(alt_id))
    battle = altart_sprite(faction, alt_id) if alt_id in altart.ICON_FROM_BATTLE else None
    return altart.icons(alt_id, data, painted, town, battle)


def write(path, data):
    # file names come from the other mods: one with ".." would be written outside the mod being built
    if ".." in path.parts:
        sys.exit(f"{path}: a file name from a mod leads out of its folder")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json(path, obj):
    write(path, json.dumps(obj, indent="\t", ensure_ascii=False).encode())


def recolor_asset(archive, key, ref, alt_id, faction, out, prefix):
    """Copy the sprite(s) behind `ref` under a new name, repainted. Returns the new ref."""
    materials = PAINT.get(alt_id)
    stem = re.sub(r"\.(def|png|bmp|json)$", "", ref, flags=re.I)
    ext = ref[len(stem):]
    # Keep the folder name: Bulwark's small and large portraits share their file names.
    # Asylum has one more level: iconsSmall/creatures/<name>.
    parts = stem.split("/")
    kept = parts[-3:] if parts[-2].lower() == "creatures" else parts[-2:]
    folder, name = kept[0], kept[-1]
    new_stem = "/".join([prefix, alt_id, *kept])
    if alt_id in souleater.UNITS:
        scenery = portrait_scenery(faction) if key == "iconLarge" else None
        write(out / f"content/sprites/{new_stem}{ext}", souleater.picture(alt_id, key, scenery))
        return new_stem + ext
    found = False
    for root in ("sprites", "data"):
        if archive.has(f"{root}/{stem}.def"):
            data = archive.read(f"{root}/{stem}.def")
            painted = (altart_sprite(faction, alt_id) if key == "animation" and alt_id in altart.UNITS
                       else recolor_def(data, materials))
            if key == "map" and alt_id in altart.ON_MAP:
                painted = altart.map_sprite(alt_id, data, painted, altart_town(faction))
            write(out / f"content/{root}/{new_stem}.def", painted)
            found = True
        image = f"{root}/{stem}.png"
        if not archive.has(image) and key.startswith("icon"):
            image = f"{root}/{stem}.bmp"  # written back as PNG under the same name
        if archive.has(image):
            data = archive.read(image)
            if folder.lower().startswith("icons") or key.startswith("icon"):
                if faction not in FRAMED_PORTRAITS:
                    if alt_id in altart.UNITS:
                        data = altart_icons(faction, alt_id)[key == "iconSmall"]
                    else:
                        data = recolor_icon(data, materials, mod_portrait_background(faction),
                                            OUTLINE.get(alt_id))
            else:
                plain, data = data, recolor_frame(data, materials)
                if key.startswith("mapAttack") and alt_id in altart.ON_MAP:
                    data = altart.fight(alt_id, plain, data, altart_town(faction), key.endswith("Left"))
            write(out / f"content/{root}/{new_stem}.png", data)
            found = True
        if archive.has(f"{root}/{stem}.json"):
            anim = loads(archive.read(f"{root}/{stem}.json"))
            base = anim.get("basepath", "")
            first = {}  # a picture may stand in several groups; altart knows it by its first place
            sequenced = {}
            for row in anim.get("sequences", []):
                for number, name in enumerate(row["frames"]):
                    sequenced.setdefault(name, {"file": name, "group": row["group"], "frame": number})
            for frame in [*anim.get("images", []), *sequenced.values()]:
                source = f"{root}/{base}{frame['file']}"
                if not archive.has(source):
                    source = f"data/{base}{frame['file']}"
                png = archive.read(source)
                if "overlay" not in frame["file"].lower():
                    plain, png = png, recolor_frame(png, materials)
                    if key == "animation" and alt_id in altart.UNITS:
                        place = first.setdefault(frame["file"], f"{frame['group']}.{frame['frame']}")
                        png = altart.frame(alt_id, place, plain, png, altart_town(faction))
                    elif key == "map" and alt_id in altart.ON_MAP:
                        first.setdefault("original", plain)
                        png = altart.map_frame(alt_id, frame["frame"], plain, png, first["original"], altart_town(faction))
                write(out / f"content/{root}/{new_stem}/{frame['file']}", png)
                # the game reads a frame's shadow and selection outline from files next to it
                for layer in ("-shadow", "-overlay"):
                    side, ext_at = source.rsplit(".", 1)
                    if archive.has(f"{side}{layer}.{ext_at}"):
                        name, suffix = frame["file"].rsplit(".", 1)
                        write(out / f"content/{root}/{new_stem}/{name}{layer}.{suffix}",
                              archive.read(f"{side}{layer}.{ext_at}"))
            anim["basepath"] = f"{new_stem}/"
            write_json(out / f"content/{root}/{new_stem}.json", anim)
            found = True
    if not found:
        sys.exit(f"sprite not found: {ref}")
    return new_stem + ext


def find_structure(archive, faction, key):
    if faction in MOD_TOWNS:
        return mod_source(faction)["town"]["structures"][key]
    for name in archive.names:
        if name.startswith(f"config/{config_folder(faction)}/") and name.endswith(".json"):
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
    archives = [Archive(p) for p in MODS.glob("hota/**/content.zip")]
    archives += [Archive(MODS / "tears-of-ashan/content.zip"),
                 content_of("asylum-town")]
    archives += [mod_source(faction)["archive"] for faction in MOD_TOWNS]
    for archive in archives:
        for name in archive.names:
            if name.endswith("polish.json"):
                strings.update(loads(archive.read(name)))
    # translations added next to the installed mods' archives
    for mod in ("highlands-town", "ruins-town", "tears-of-ashan", SUBMODS / "polish-texts"):
        for path in sorted(MODS.glob(f"{mod}/**/Content/translation/polish*.json")):
            strings.update(loads(path.read_bytes()))
    strings.update(loads((MODS / SUBMODS / "fairy/content/translation/polish.json").read_bytes()))
    return strings


def generate(output, out):
    mod_id = f"{REFORGED}.{output['id']}"
    toa = Archive(MODS / "tears-of-ashan/content.zip")
    polish_in = polish_strings()
    polish = {}
    creature_files, faction_files, hero_files = [], [], []

    for faction in output["factions"]:
        alts, owner = ALTS[faction], owner_of(faction)
        archive = town_archive(faction)
        patch = f"config/creatures/{faction}/rebalance.json"
        rebalance = loads(toa.read(patch)) if toa.has(patch) else {}
        patches = [*creature_patches(faction), rebalance]
        creatures, links, town_creatures, structures, buildings = {}, {}, [], {}, {}
        # The game replaces the whole line-up, so levels without an alternate must stay in it.
        if faction in MOD_TOWNS:
            town_creatures = copy.deepcopy(mod_source(faction)["town"]["creatures"])

        by_level = {}
        for position, alt in enumerate(alts, start=1):
            level = alt.get("level", position)
            by_level[level] = alt
            unit = copy.deepcopy(upgraded_creature(faction, archive, alt["up"]))
            for changes in patches:
                merge(unit, changes.get(f"{owner}:{alt['up']}", {}))
            usual = (polish_in.get(f"creatures.{owner}.{alt['up']}.name.singular")
                     or polish_in.get(f"creatures.tears-of-ashan.{alt['up']}.name.singular")
                     or unit["name"]["singular"])
            # Upgrades the town mod already gives the standard creature: the game replaces the
            # list, so they have to be in the new one.
            further = [name if ":" in name else f"{owner}:{name}"
                       for name in unit.get("upgrades", [])]
            unit.pop("index", None)
            unit["name"] = {"singular": alt["en"][0], "plural": alt["en"][1]}
            unit["upgrades"] = [f"{owner}:{alt['up']}"]
            # the description of `up` names abilities the alternate may not have
            unit["description"] = ("An alternate upgrade. Its statistics and abilities show how it "
                                   "differs from the usual one.")
            polish[f"creatures.{mod_id}.{alt['id']}.description"] = (
                f"W porównaniu z jednostką „{usual}” {DIFFERENCE_PL[alt['id']]}.")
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
                for source in (f"{owner}.{alt['up']}", f"tears-of-ashan.{alt['up']}"):
                    translated = polish_in.get(f"creatures.{source}.bonus.{name}")
                    if translated:
                        polish[f"creatures.{mod_id}.{alt['id']}.bonus.{name}"] = translated
            for name, text in ABILITIES_PL.get(alt["id"], {}).items():
                polish[f"creatures.{mod_id}.{alt['id']}.bonus.{name}"] = text
            abilities.update(copy.deepcopy(alt["add"]))
            # experience would give a dropped ability back, as a type the engine retired
            if "dropExp" in alt:
                unit["stackExperience"] = [row for row in unit["stackExperience"]
                                           if row["bonus"]["type"] not in alt["dropExp"]]
            if alt["id"] in STACK_EXPERIENCE_PL:
                texts = STACK_EXPERIENCE_PL[alt["id"]]
                if len(texts) != len(unit.get("stackExperience", [])):
                    sys.exit(f"{alt['id']}: {alt['up']} has another number of experience bonuses")
                for index, text in enumerate(texts):
                    polish[f"creatures.{mod_id}.{alt['id']}.bonus.stackExperience{index}"] = text
            # the Factory's experience rows that take fear away have "PLACEHOLDER" for a text
            for index, row in enumerate(unit.get("stackExperience", [])):
                bonus = row["bonus"]
                if bonus.get("description") == "PLACEHOLDER" and bonus["type"] == "FEARFUL":
                    bonus["description"] = "{Fearless}\nImmune to Fear ability."
                    polish[f"creatures.{mod_id}.{alt['id']}.bonus.stackExperience{index}"] = (
                        "{Nieustraszony}\nOdporny na strach.")
            if alt["id"] in SLIPPERY:
                abilities["slippery"] = {"type": "OPPORTUNITY_ATTACK_IMMUNITY"}
            if alt["id"] in GUARDED:
                abilities["allRoundGuard"] = {"type": "FLANKING_IMMUNITY"}

            graphics = unit["graphics"]
            if alt["id"] in ON_MAP_AS:
                graphics["map"] = upgraded_creature(faction, archive, ON_MAP_AS[alt["id"]])["graphics"]["map"]
            if "missile" in alt:
                graphics["missile"]["projectile"] = alt["missile"]
            for key in ("animation", "map", "iconSmall", "iconLarge",
                        "mapAttackFromRight", "mapAttackFromLeft"):
                if key in graphics:
                    graphics[key] = recolor_asset(archive, key, graphics[key], alt["id"],
                                                  faction, out, output["prefix"])
            creatures[alt["id"]] = unit

            base = (f"core:{alt['base']}" if alt["base"] in ("halfling", "peasant")
                    else f"{owner}:{alt['base']}")
            links[base] = {"upgrades": [alt["up"], alt["id"]]}
            links[f"{owner}:{alt['up']}"] = {"upgrades": further + [alt["id"]]}
            if faction in MOD_TOWNS:
                town_creatures[level - 1].append(alt["id"])
            else:
                town_creatures.append([alt["base"], alt["up"], alt["id"]])

            old = find_structure(archive, faction, f"dwellingUpLvl{level}")
            structure = {k: old[k] for k in ("x", "y", "z", "border") if k in old}
            structure.update(animation="town-screen/cyan", area="town-screen/cyan")
            structures[f"dwellingUp2Lvl{level}"] = structure
            buildings[f"dwellingUp2Lvl{level}"] = {
                "name": f"Alt. {alt['en'][0]} dwelling",
                "description": f"Allows you to recruit {alt['en'][1]}.",
                "mode": "auto",
                "requires": ["allOf", [f"dwellingUpLvl{level}"]],
            }
            key = f"building.{mod_id}.{faction}.dwellingUp2Lvl{level}"
            # the unit's name alone: with "Siedlisko: " before it the town hall cuts long ones off
            polish[f"{key}.name"] = alt["pl"][1]
            polish[f"{key}.description"] = f"Rekrutowane jednostki: {alt['pl'][1]}."
            polish[f"creatures.{mod_id}.{alt['id']}.name.singular"] = alt["pl"][0]
            polish[f"creatures.{mod_id}.{alt['id']}.name.plural"] = alt["pl"][1]

        for number, horde in horde_levels(faction).items():
            upgraded = f"horde{number}Upgr"
            old = find_structure(archive, faction, upgraded)
            structure = {k: old[k] for k in ("x", "y", "z", "border") if k in old}
            structure.update(animation="town-screen/cyan", area="town-screen/cyan",
                             hidden=True, builds=upgraded)
            structures[f"{upgraded}2"] = structure
            buildings[f"{upgraded}2"] = {
                "name": "Horde dwelling",
                "description": f"Increases {by_level[horde]['en'][1]} production.",
                "mode": "auto",
                "requires": ["allOf", [upgraded]],
            }
            polish[f"building.{mod_id}.{faction}.{upgraded}2.name"] = "Hodowla"
            polish[f"building.{mod_id}.{faction}.{upgraded}2.description"] = (
                f"Zwiększa przyrost: {by_level[horde]['pl'][1]}.")

        for creature, name in REDRAWN.get(faction, {}).items():
            graphics = dict(upgraded_creature(faction, archive, creature)["graphics"])
            if name in ON_MAP_AS:
                graphics["map"] = upgraded_creature(faction, archive, ON_MAP_AS[name])["graphics"]["map"]
            links[f"{owner}:{creature}"]["graphics"] = {
                key: recolor_asset(archive, key, graphics[key], name, faction, out, output["prefix"])
                for key in ("animation", "map", "iconSmall", "iconLarge")}

        if faction == "asylum":
            animation = links[f"{owner}:sadphanton"]["graphics"]["animation"]
            pictures, changes = renner.build(archive, (out / "content/sprites" / animation).read_bytes(),
                                             f"{output['prefix']}/heroes/renner")
            for path, data in pictures.items():
                write(out / "content" / path, data)
            write_json(out / f"content/config/{faction}-heroes.json", changes)
            hero_files.append(f"config/{faction}-heroes.json")

        creatures.update(links)
        write_json(out / f"content/config/{faction}-creatures.json", creatures)
        write_json(out / f"content/config/{faction}-town.json", {
            f"{owner}:{faction}": {"town": {
                "creatures": town_creatures,
                "structures": structures,
                "buildings": buildings,
            }}})
        creature_files.append(f"config/{faction}-creatures.json")
        faction_files.append(f"config/{faction}-town.json")

    write_json(out / "content/translation/polish.json", polish)
    write_json(out / "mod.json", {
        "name": output["name"],
        "description": output["description"],
        "author": "local",
        "version": "1.0.0",
        "modType": "Creatures",
        "compatibility": {"min": "1.8.0"},
        "depends": output["depends"],
        **({"softDepends": output["softDepends"]} if output.get("softDepends") else {}),
        "conflicts": output["conflicts"],
        "creatures": creature_files,
        "factions": faction_files,
        **({"heroes": hero_files} if hero_files else {}),
        "polish": {
            "name": output["pl_name"],
            "description": output["pl_description"],
            "translations": ["translation/polish.json"],
        },
    })
    print(f"built {mod_id}: {sum(len(ALTS[f]) for f in output['factions'])} creatures, "
          f"{len(polish)} Polish strings")


def check_mods(extra=()):
    """Exit naming every mod that is read and not installed."""
    needed = [*MOD_TOWNS.values(), "asylum-town", "hota.factory", "hota.bulwark", "tears-of-ashan",
              *commanders.MODS, f"{REFORGED}.new-towns-balance", f"{REFORGED}.fairy", *extra]
    needed += [mod for table in (PATCHES, PATCH_FILES) for mods in table.values() for mod in mods]
    missing = [mod for mod in dict.fromkeys(needed) if not (mod_dir(mod) / "mod.json").is_file()]
    if missing:
        sys.exit(f"mods not installed in {MODS}: {', '.join(missing)}\n"
                 "VCMI_MODS names another Mods directory; gen.py builds the alt-* submods")


def check_commander_archives():
    urls = {name: cathedral.URL.format(name=name, commit=commit) for name, commit in cathedral.ARCHIVES.items()}
    urls.update(commanders.ARCHIVES)
    missing = [name for name in urls if not (SOURCES / f"{name}.zip").is_file()]
    if missing:
        sys.exit("new-towns-balance has no pictures without these archives in "
                 f"{SOURCES}: " + ", ".join(f"{name}.zip from {urls[name]}" for name in missing))


def balance_art(staging):
    """Pictures and sounds new-towns-balance names: the commanders of townCommanders.json, the portraits of
    newHeroes.json and heroes.json and the town hall window of factions.json. Returns the folders it built, relative to `staging`."""
    content = SUBMODS / "new-towns-balance/content"
    highlands = town_archive("highlands")
    files = commanders.build(MODS, SOURCES)
    files |= heroes.build(highlands.read)
    files |= cathedral.build(SOURCES)
    files |= cathedral.specialty(content_of("tears-of-ashan.toa-cathedral-town"),
                                 files[f"sprites/{cathedral.FOLDER}/dogs/CATHL1L.def"], game_archive("H3sprite.lod"))
    files |= hound.build(SOURCES, functools.partial(repaint, materials=PAINT["inquisitionHound"]))
    files |= hall.build(highlands.read(hall.PICTURE), game_archive("H3bitmap.lod"))
    for path, data in files.items():
        write(staging / content / path, data)
    return [content / kind / Path(commanders.FOLDER).parts[0] for kind in ("sprites", "sounds")]


def atlantis_pictures(source):
    """Every picture of the town mod, grouped as they share a palette: (colours, hard edges, {name in the mod: PNG}).
    The clickable areas of the town screen, their yellow borders and the outlines and shadows stay as they are."""
    archive = source["archive"]
    groups = collections.defaultdict(dict)
    for low, name in sorted(archive.names.items()):
        match = re.match(r"(data|sprites)/atlantis/(.+)\.png$", low)
        if not match or low.endswith(("-area.png", "-border.png", "-shadow.png", "-overlay.png")):
            continue
        rest = match[2]
        creature = rest.startswith(("battle/", "map/units/"))
        if creature:
            group = (64, True, rest.rsplit("/", 1)[0])          # the frames of one animation
        elif rest.startswith(("creatures/", "heroes/", "town/icons/")):
            group = (64, False, rest)                           # a portrait or an icon has its own colours
        elif rest.startswith("creature-bg"):
            group = (256, False, rest)
        else:                                                   # the paintings: a building matches its background
            group = (256, False, rest.split("/")[0])
        groups[group][match[1] + name[len(match[1]):]] = archive.read(name)
    for (colours, hard, _), pictures in groups.items():
        yield colours, hard, pictures


def atlantis_scenery(border):
    """The town behind the creatures on their icons, framed like the portrait `border` of the town mod."""
    background = mod_source("atlantis")["archive"].read("data/atlantis/town/background.png")
    return altart.atlantis.scenery(background, border)


def atlantis_icons(content):
    """Give the town mod's creatures, and the heroes who lead them, icons cut from the battle figures in `content`.
    Reads the icons it replaces for their outer line."""
    source = mod_source("atlantis")
    archive, made = source["archive"], {}
    for line in source["town"]["creatures"]:
        for cid in line:
            name = cid.split(":")[-1]
            graphics = source["creatures"][name]["graphics"]
            stem = re.sub(r"\.json$", "", graphics["animation"], flags=re.I)
            anim = loads(archive.read(f"sprites/{stem}.json"))
            frame = (content / "sprites" / anim["basepath"] / "hold-00.png").read_bytes()
            paths = [content / "data" / f"{re.sub(r'[.]png$', '', graphics[key])}.png" for key in ("iconLarge", "iconSmall")]
            behind = atlantis_scenery(paths[0].read_bytes())
            pictures = altart.atlantis.icons(name, frame, behind, *(path.read_bytes() for path in paths))
            for path, data in zip(paths, pictures):
                path.write_bytes(data)
            made[name] = pictures
    heroes = {}
    for ref in source["info"]["heroes"]:
        merge(heroes, source["read"](ref))
    for hero in heroes.values():
        creature = hero["specialty"].get("creature", "").split(":")[-1]
        if creature in made:
            paths = [content / "data" / f"{re.sub(r'[.]png$', '', hero['images'][key])}.png"
                     for key in ("specialtyLarge", "specialtySmall")]
            large, small = made[creature]
            for path, data in zip(paths, altart.atlantis.specialty(large, *(path.read_bytes() for path in paths), small)):
                path.write_bytes(data)


def atlantis_art(staging):
    """The commander of Atlantis and the town's pictures, made to look like the game's. Returns the folders it built,
    relative to `staging`."""
    content = SUBMODS / "atlantis/content"
    border = town_portraits("atlantis")[1]          # of an upgraded unit, whose frame is gold
    buffer = io.BytesIO()
    border.save(buffer, "PNG")
    behind = Image.open(io.BytesIO(atlantis_scenery(buffer.getvalue()))).convert("RGB")
    for path, data in siren.build(MODS, behind).items():
        if path.endswith(".def"):
            data = altart.atlantis.aged_def(data)
        elif path.endswith(".png") and not path.endswith(("-shadow.png", "-overlay.png")):
            data = altart.atlantis.aged({path: data}, hard=False)[path]
        write(staging / content / path, data)
    for colours, hard, pictures in atlantis_pictures(mod_source("atlantis")):
        for path, data in altart.atlantis.aged(pictures, colours, hard).items():
            if re.match(r"data/atlantis/heroes/[a-z]+-(large|small)\.png$", path, flags=re.I):
                data = altart.atlantis.hero(pictures[path])
            write(staging / content / path, data)
    atlantis_icons(staging / content)
    return [content / "sprites" / Path(siren.FOLDER).parts[0], content / "sounds" / Path(siren.FOLDER).parts[0],
            content / "sprites/atlantis", content / "data/atlantis"]


def age_folder(content):
    """The same for the alternative units, which are already built: a folder of frames shares one palette, a portrait
    has its own. The shadows beside the frames stay; the outlines are drawn anew round the added elements. Their
    icons are cut from their own figures."""
    groups = collections.defaultdict(dict)
    for path in sorted(content.rglob("*.png")):
        if not path.stem.endswith(("-shadow", "-overlay")):
            groups[path if path.parent.name == "creatures" else path.parent][path] = path.read_bytes()
    for pictures in groups.values():
        for path, data in altart.atlantis.aged(pictures).items():
            path.write_bytes(data)
    # only a battle frame's overlay is its selection outline, on the map that file holds the owner's colour
    for path in sorted(content.rglob("battle/*/*-overlay.png")):
        frame = path.with_name(path.name.replace("-overlay", ""))
        path.write_bytes(altart.atlantis.outline(frame.read_bytes()))
    for large in sorted(content.glob("data/altat/*/atlantis/creatures/*-large.png")):
        unit, alt = large.name[:-len("-large.png")], large.parents[2].name
        small = large.with_name(f"{unit}-small.png")
        frame = (content / "sprites/altat" / alt / "battle" / unit / "hold-00.png").read_bytes()
        pictures = altart.atlantis.icons(unit, frame, atlantis_scenery(large.read_bytes()), large.read_bytes(),
                                         small.read_bytes())
        for path, data in zip((large, small), pictures):
            path.write_bytes(data)


def install(staging, paths):
    """Move the built folders into MODS. The installed ones move into the staging folder and go with it.
    If a move fails, all of them move back first."""
    started = []
    try:
        for path in paths:
            target, aside = MODS / path, staging / "old" / path
            started.append(path)
            if target.exists():
                aside.parent.mkdir(parents=True, exist_ok=True)
                target.rename(aside)
            target.parent.mkdir(parents=True, exist_ok=True)
            (staging / path).rename(target)
    except BaseException:
        for path in reversed(started):
            target, aside = MODS / path, staging / "old" / path
            if not (staging / path).exists():  # the built one is in place
                target.rename(staging / path)
            if aside.exists():
                aside.rename(target)
        raise


def main():
    check_mods()
    check_commander_archives()
    # Build beside Mods, on the same filesystem, and swap at the end: a run that fails changes nothing.
    with tempfile.TemporaryDirectory(prefix="gen-staging-", dir=MODS.resolve().parent) as folder:
        staging = Path(folder)
        for output in OUTPUTS:
            generate(output, staging / SUBMODS / output["id"])
            if output["factions"] == ["atlantis"]:
                age_folder(staging / SUBMODS / output["id"] / "content")
        art = balance_art(staging) + atlantis_art(staging)
        install(staging, [*(SUBMODS / output["id"] for output in OUTPUTS), *art])
    print(f"installed into {MODS}")


if __name__ == "__main__":
    main()
