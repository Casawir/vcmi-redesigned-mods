# Alternatywne ulepszenia dla Fabryki, Warowni i Azylu (VCMI 1.7)

`gen.py` tworzy dwa mody z drugim ulepszeniem dla każdej jednostki:

- `alt-factory-bulwark` dla Fabryki i Warowni,
- `alt-asylum` dla Azylu.

Grafik w repo nie ma. Generator przekolorowuje grafiki modów zainstalowanych na Twoim komputerze.

## Wymagania

- VCMI z flatpaka (`eu.vcmi.VCMI`), bo skrypty szukają modów w `~/.var/app/eu.vcmi.VCMI`
- mody HotA, Tears of Ashan i Asylum Town (z New Terrains: Stardust), zainstalowane w launcherze VCMI
- Python 3 z biblioteką Pillow

## Instalacja

    python3 -I gen.py

Potem włącz oba mody w launcherze. Ponowne uruchomienie kasuje je i tworzy od nowa.

## Flankowanie i atak w plecy

To zmiana silnika, a nie mod. Jest na gałęzi
[`flanking`](https://github.com/Casawir/vcmi-redesigned/tree/flanking) forka VCMI 1.7.5 i trzeba ją
zbudować samemu. Mody z tego repo działają też bez niej.

## Balans

- `balance.py` porównuje w symulacji walk każde nowe ulepszenie ze standardowym.
- `towns.py` porównuje armie trzynastu zamków, z kosztami, przyrostem i umiejętnościami bohaterów.

To uproszczony model, więc wyniki nie zastępują rozegrania partii.

`core-creatures/`, `core-factions/` i `core-heroclasses.json` to kopie konfiguracji z
[VCMI](https://github.com/vcmi/vcmi) na licencji GPL 2.0 lub nowszej.
