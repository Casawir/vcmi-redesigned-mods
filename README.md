# Alternatywne ulepszenia dla Fabryki i Warowni (VCMI 1.7)

`gen.py` tworzy moda `alt-factory-bulwark`: drugie ulepszenie dla każdej jednostki Fabryki i Warowni.
Grafik w repo nie ma. Generator przekolorowuje grafiki HotA zainstalowanego na Twoim komputerze.

## Wymagania

- VCMI z flatpaka (`eu.vcmi.VCMI`), bo skrypty szukają modów w `~/.var/app/eu.vcmi.VCMI`
- mody HotA i Tears of Ashan, zainstalowane w launcherze VCMI
- Python 3 z biblioteką Pillow

## Instalacja

    python3 -I gen.py

Potem włącz moda `alt-factory-bulwark` w launcherze. Ponowne uruchomienie kasuje i tworzy moda od nowa.

## Balans

- `balance.py` porównuje w symulacji walk każde nowe ulepszenie ze standardowym.
- `towns.py` porównuje armie dwunastu zamków, z kosztami, przyrostem i umiejętnościami bohaterów.

To uproszczony model, więc wyniki nie zastępują rozegrania partii.

`core-creatures/`, `core-factions/` i `core-heroclasses.json` to kopie konfiguracji z
[VCMI](https://github.com/vcmi/vcmi) na licencji GPL 2.0 lub nowszej.
