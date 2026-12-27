# Alternatywne ulepszenia dla dziesięciu zamków (VCMI 1.8)

`gen.py` tworzy mody z drugim ulepszeniem jednostek:

| Mod | Zamek w grze | Nowe jednostki |
|---|---|---|
| `alt-factory-bulwark` | Fabryka i Warownia | 15 |
| `alt-asylum` | Azyl | 7 |
| `alt-abyss` | Głębia | 7 |
| `alt-courtyard` | Dwór | 6 |
| `alt-preserve` | Rezerwat | 7 |
| `alt-forge` | Kuźnia | 6 |
| `alt-highlands` | Gród Run | 8 |
| `alt-ruins` | Ruiny | 6 |
| `alt-cathedral` | Katedra | 7 |

Dwór, Kuźnia i Ruiny mają mniej, bo na jednym poziomie drugi wybór daje już sam mod zamku.

Wersja dla VCMI 1.7 jest na gałęzi `vcmi-1.7`.

Grafik z gry i modów w repo nie ma. Generator przekolorowuje grafiki modów zainstalowanych na Twoim
komputerze. Jednostkom Fabryki, Warowni, Azylu, Rezerwatu, Grodu Run, Ruin i Katedry dodaje też nowy
element (rogi, skrzydła, płomienie): kod jest w `altart`, a części pochodzą z pliku `H3sprite.lod` Twojej
gry, z modów i z jednego zdjęcia na licencji CC0 (`altart/axe.txt`).

`alt-highlands` zmienia też wygląd zwykłego Ognistego gladiatora z modu Highlands Town, żeby było widać
krasnoluda: w walce i na portretach ogień zostaje tylko na cepie, a na mapie ognia nie ma. Statystyki i pliki
tego modu się nie zmieniają.

## Wymagania

- VCMI 1.8; skrypty szukają modów w `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods`
- mody HotA, Tears of Ashan, Asylum Town (z New Terrains: Stardust), Abyss Town, Courtyard,
  Preserve i Forge w wydaniach dla 1.8 (w Preserve podmod Forest Reborn)
- mody Highlands Town (od 3.06) i Ruins (od 2.0.39), oba w odsłonie Modern, oraz włączony w Tears of Ashan
  podmod Cathedral
- Tears of Ashan w 1.8 wymaga w HotA wyłączonego menu głównego i włączonych ikon premii Cove
- Python 3 z biblioteką Pillow

## Instalacja

    python3 -I gen.py

Trwa to kilka minut.

Inny katalog `Mods` wskazuje zmienna `VCMI_MODS`. Obok niego musi być katalog `Data` z plikiem
`H3sprite.lod`.

Skrypt zapisuje też obrazki i dźwięki dowódców w `Mods/balans-nowych-miast`, w katalogach
`content/sprites/balans` i `content/sounds/balans`. Jeśli kopiujesz mody `alt-*` do innego katalogu
`Mods`, skopiuj też te dwa.

Potem włącz te mody w launcherze. Ponowne uruchomienie tworzy je od nowa i podmienia na końcu, więc
nieudane nie zmienia zainstalowanych.

## Nowe wersje cudzych modów

    python3 -I apply_updates.py KATALOG_MODS modSettings.json highlands-town=ROZPAKOWANY_KATALOG ...

Skrypt wymienia katalogi modów `hota`, `highlands-town`, `ruins-town` i `tears-of-ashan` na pobrane wersje,
a zachowuje lokalne zmiany: polskie teksty (w `highlands-town` i `ruins-town` także nazwy i opisy
modów), poprawkę Przystani w HotA, strażników świątyni Uriela i usunięte dźwięki. Gdy nowa wersja nie ma
już pliku ze strażnikami, skrypt przerywa i nie rusza tego moda. Aktualizacja w launcherze te zmiany
kasuje. Potem skopiuj `balans-nowych-miast`, uruchom `gen.py` i zacznij nową grę.

## Słabszy atak

`weaker-attack` to osobny mod, który nie wymaga generatora ani innych modów. Atak ponad obronę celu
dodaje 2,5% obrażeń za punkt zamiast 5%, najwyżej +150% zamiast +300%, więc bitwy trwają dłużej, także
z neutralnymi potworami. Skopiuj katalog `weaker-attack` do katalogu `Mods` gry i włącz mod
w launcherze przed rozpoczęciem nowej gry. Zapis gry rozpoczętej bez niego nie wczyta się, gdy mod
jest włączony.

## Rozwój RPG

`rpg-rozwoj` wymaga silnika z forka. Skopiuj katalog do `Mods` gry i włącz mod przed rozpoczęciem
nowej gry.

- Przy awansie wybierasz cechę główną i dowolną umiejętność dostępną dla klasy bohatera.
- Bohater startuje bez umiejętności i sam je dobierasz. Liczbę umiejętności ogranicza tylko poziom.
- Od 15. poziomu bohater co 5 poziomów dobiera specjalizację.
- W bitwie każdy bohater może zamiast czaru uderzyć oddział wroga i wydawać rozkazy.

## Nowe umiejętności

`nowe-umiejetnosci` dodaje 16 umiejętności pobocznych: Zastraszanie, Klątwa, Anatomia, Uderzenie,
Zwinność, Natarcie, Zemsta, Unik, Sztuka wojenna, Szkolenie czempiona, Szkolenie elitarne, Tłumienie,
Siła magii, Elektromancja, Więź Mocy i Rezerwy many. Ustawia też szansę pecha na 1/24, 2/24 i 3/24 przy
szczęściu -1, -2 i -3, także z włączonym Tears of Ashan. Skopiuj katalog do `Mods` gry i włącz mod przed
rozpoczęciem nowej gry.

## Balans nowych miast

`balans-nowych-miast` zmienia mody Highlands Town (Gród Run), Ruins, Cathedral i Warownię z HotA, nie
ruszając ich plików. Wymaga tych modów, `tears-of-ashan` i `nowe-umiejetnosci`, a silnik musi być
z forka (zaklęcia płatne surowcami). Skopiuj katalog do `Mods` gry i włącz go razem z nimi przed
rozpoczęciem nowej gry.

- Gród Run i Warownia mają te same runy: Runoznawstwo (poziomy run w walce) i Znajomość run
  (12 zaklęć run, w tym leczenia i szybkości). Za runę płaci się surowcami zamiast maną, a rzucenie
  liczy się jako czar bohatera w turze. Kamieni runicznych i ich sklepu nie ma.
- W Grodzie Run Znajomości run uczy Dom znajomości run, a runiczne świątynie dają po 1 startowym
  poziomie run, w granicach Runoznawstwa.
- Runy wskrzeszenia przywracają mniej zdrowia (Moc x 50 zamiast x 100), a Runy smoka
  dodają obronę tak, jak mówi ich opis.
- Amazonki i Walkirie błogosławią tylko siebie.
- Specjaliści od jednostek w Grodzie Run dostają tyle co w innych zamkach (20%, przy 1. poziomie 10%).
- Ruiny: droższe siedliska, Zaostrzone pale dają +1 Wendigo tygodniowo (zamiast +2), a Unik pochodzi
  z `nowe-umiejetnosci`.
- Katedra: Akolita, Adept, Mroczny Paladyn i Mroczny Templariusz rzucają Modlitwę i Boską siłę na poziomie
  podstawowym, czyli na jeden oddział, a przyrost Adepta i Egzorcysty to 3 tygodniowo.
- Dowódcy: Kamienna skóra w Grodzie Run, Spowolnienie i Przyspieszenie w Ruinach, a w Katedrze nowy
  dowódca (Spowiednik) zamiast zwykłego oddziału.
- Melisa i Cordelia dają 10% Tarczy ognia, Zemsta Elisabeth dotyczy tylko Oprawców i Katów.
- Opancerzone działo kosztuje 3000 zamiast 6000.

### Dowódcy z własnym wyglądem

`gen.py` składa obrazki i dźwięki dowódców, którzy wyglądali jak zwykła jednostka albo nie pasowali do swojego
zamku. Statystyki, umiejętności i czary dowódców z tej tabeli się nie zmieniają, poza Ruinami, Katedrą i Grodem Run
opisanymi wyżej.

| Zamek | Dowódca | Skąd postać |
|---|---|---|
| Zamek | Paladyn | kremlin-town |
| Bastion | Leszy | kremlin-town |
| Forteca | Królowa Śniegu | podmod `toa-sanctuary-town` z Tears of Ashan |
| Inferno | Asmodeusz | podmod `toa-sanctuary-town` z Tears of Ashan |
| Nekropolia | Biała Dama | cradle-town |
| Loch | Mroczna Czarodziejka | nevermore-town |
| Twierdza | Szaman Rosomaka | kremlin-town |
| Wrota Żywiołów | Alkonost | kremlin-town |
| Gród Run | Kowal run | kremlin-town |
| Rezerwat | Kreci druid | podmod `classic` z Preserve |
| Azyl | Demon snów | Asylum Town, w ciemniejszych kolorach |
| Ruiny | Myśliwy i Traper | podmod `legacy` z Ruins |
| Katedra | Spowiednik | kremlin-town |
| Warownia | Wielki Szaman | ark-town |

Podmody nie muszą być włączone, wystarczy, że są zainstalowane. Pobierz cztery archiwa i zapisz je w
`~/.cache/vcmi-mods-sources` (inny katalog: `VCMI_ART_SOURCES`):

| Plik | Autor moda |
|---|---|
| [`ark-town.zip`](https://github.com/vcmi-mods/ark-town/archive/0709148a11bd578c45658e862890fbba1d73cc58.zip) | Vovan1698 |
| [`cradle-town.zip`](https://github.com/vcmi-mods/cradle-town/archive/31038efcd430ea71060f5000fbb0ddb2ea012f61.zip) | Vovan1698 |
| [`kremlin-town.zip`](https://github.com/vcmi-mods/kremlin-town/archive/4b9419ee7621b99a02cb883df47ef4c90cba2d82.zip) | Olegmods.INC i inni |
| [`nevermore-town.zip`](https://github.com/vcmi-mods/nevermore-town/archive/138c508e60a2a0024f80da4dc92bec15c7aaa3cf.zip) | Vovan1698 |

## Flankowanie i atak w plecy

To zmiana silnika, a nie mod. Trzeba zbudować samemu forka
[vcmi-redesigned](https://github.com/Casawir/vcmi-redesigned). Forka wymagają też `rpg-rozwoj`
i `balans-nowych-miast`. Alternatywne ulepszenia, Nowe umiejętności i Słabszy atak działają bez niego.

Gałąź `main` silnika ma też atak okazyjny i dwie odporności, które `gen.py` daje części
alternatywnych jednostek:

- nieuchwytność (bez ataku okazyjnego): Tancerka jadu, Karmazynowa Modliszka, Wilk stadny,
  Szponiasta ornia, Wysysacz krwi, Sabotażysta, Sokół nocny, Jadowity kuroliszek
- czujność (bez premii za atak w plecy i flankowanie): Pawężnik niezłomny, Krab rafowy, Krwawa
  ośmiornica, Żelazny Homunkul, Pancernik bastionowy, Automat strażniczy, Huskarl, Omszały kolos,
  Rycerz pokutny

## Balans

- `balance.py` porównuje w symulacji walk każde nowe ulepszenie ze standardowym.
- `towns.py` porównuje armie dwudziestu zamków, z kosztami, przyrostem i umiejętnościami bohaterów.

Oba liczą obrażenia tak jak przy włączonym `weaker-attack`, a `towns.py` bierze też koszty siedlisk
z `balans-nowych-miast`. To uproszczony model, więc wyniki nie zastępują rozegrania partii.

`core-creatures/`, `core-factions/` i `core-heroclasses.json` to kopie konfiguracji z
[VCMI](https://github.com/vcmi/vcmi) na licencji GPL 2.0 lub nowszej.
