# Alternatywne ulepszenia dla siedmiu zamków (VCMI 1.8)

`gen.py` tworzy mody z drugim ulepszeniem jednostek:

| Mod | Zamek w grze | Nowe jednostki |
|---|---|---|
| `alt-factory-bulwark` | Fabryka i Warownia | 15 |
| `alt-asylum` | Azyl | 7 |
| `alt-abyss` | Głębia | 7 |
| `alt-courtyard` | Dwór | 6 |
| `alt-preserve` | Rezerwat | 7 |
| `alt-forge` | Kuźnia | 6 |

Dwór i Kuźnia mają mniej, bo na jednym poziomie drugi wybór daje już sam mod zamku.

Wersja dla VCMI 1.7 jest na gałęzi `vcmi-1.7`.

Grafik w repo nie ma. Generator przekolorowuje grafiki modów zainstalowanych na Twoim komputerze.

## Wymagania

- VCMI 1.8; skrypty szukają modów w `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods`
- mody HotA, Tears of Ashan, Asylum Town (z New Terrains: Stardust), Abyss Town, Courtyard,
  Preserve i Forge w wydaniach dla 1.8 (w Preserve podmod Forest Reborn)
- Tears of Ashan w 1.8 wymaga w HotA wyłączonego menu głównego i włączonych ikon premii Cove
- Python 3 z biblioteką Pillow

## Instalacja

    python3 -I gen.py

Potem włącz te mody w launcherze. Ponowne uruchomienie kasuje je i tworzy od nowa.

## Słabszy atak

`weaker-attack` to osobny mod, który nie wymaga generatora ani innych modów. Atak ponad obronę celu
dodaje 2,5% obrażeń za punkt zamiast 5%, najwyżej +150% zamiast +300%, więc bitwy trwają dłużej, także
z neutralnymi potworami. Skopiuj katalog `weaker-attack` do katalogu `Mods` gry i włącz mod
w launcherze przed rozpoczęciem nowej gry. Zapis gry rozpoczętej bez niego nie wczyta się, gdy mod
jest włączony.

## Balans nowych miast

`balans-nowych-miast` zmienia mody Highlands Town (Gród Run), Ruins i Cathedral, nie ruszając ich
plików. Wymaga tych trzech modów i `nowe-umiejetnosci`. Skopiuj katalog do `Mods` gry i włącz go razem
z nimi przed rozpoczęciem nowej gry.

- Runy: szału +30% zamiast +50%, eteryczności +30% / +40% obrony zamiast +80% / +100%, smoczej postaci
  +50% ataku i +30% obrony zamiast +100%, szybkości na mistrzowskim jedna tura. Te cztery kamienie mają
  jedno użycie.
- Amazonki i Walkirie błogosławią tylko siebie.
- Specjaliści od jednostek w Grodzie Run dostają tyle co w innych zamkach (20%, przy 1. poziomie 10%).
- Ruiny: droższe siedliska, działające miny Łowców, Dziki wendigo obniża obronę o 35% zamiast rzucać
  Szał, który nie działał, a Unik pochodzi z `nowe-umiejetnosci`.
- Dowódcy: Kamienna skóra w Grodzie Run, Spowolnienie i Przyspieszenie w Ruinach, a w Katedrze nowy
  dowódca (Spowiednik) zamiast zwykłego oddziału.
- Melisa i Cordelia dają 10% Tarczy ognia, Zemsta Elisabeth dotyczy tylko Oprawców i Katów.
- Opancerzone działo kosztuje 3000 zamiast 6000.

## Flankowanie i atak w plecy

To zmiana silnika, a nie mod. Trzeba zbudować samemu forka
[vcmi-redesigned](https://github.com/Casawir/vcmi-redesigned). Mody z tego repo działają też bez niej.

Gałąź `main` silnika ma też atak okazyjny i dwie odporności, które `gen.py` daje części
alternatywnych jednostek:

- nieuchwytność (bez ataku okazyjnego): Tancerka jadu, Karmazynowa Modliszka, Wilk stadny,
  Szponiasta ornia, Wysysacz krwi, Sabotażysta
- czujność (bez premii za atak w plecy i flankowanie): Pawężnik niezłomny, Krab rafowy, Krwawa
  ośmiornica, Żelazny Homunkul, Pancernik bastionowy, Automat strażniczy

## Balans

- `balance.py` porównuje w symulacji walk każde nowe ulepszenie ze standardowym.
- `towns.py` porównuje armie siedemnastu zamków, z kosztami, przyrostem i umiejętnościami bohaterów.

To uproszczony model, więc wyniki nie zastępują rozegrania partii.

`core-creatures/`, `core-factions/` i `core-heroclasses.json` to kopie konfiguracji z
[VCMI](https://github.com/vcmi/vcmi) na licencji GPL 2.0 lub nowszej.
