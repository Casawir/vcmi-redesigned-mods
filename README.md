# Antagarich Reforged (VCMI 1.8)

Jeden mod `antagarich-reforged` ze wszystkimi naszymi zmianami. Każda część to podmod, który włączasz
i wyłączasz osobno w launcherze:

| Podmod | Nazwa w launcherze | Czego wymaga | Nie działa razem z |
|---|---|---|---|
| `hero-growth` | Rozwój RPG | silnika z forka | innymi limitami umiejętności (`skills-12`, `more-secondary`, `an-expansion.skills.more-skill`) i innymi Finansami (`an-expansion.skills.estates`, `hirki-plus-patch.skills.estates`) |
| `new-skills` | Nowe umiejętności | - | modami z tymi samymi umiejętnościami: `the-great-expansion`, `tides-of-war.skills`, `an-expansion.skills.warfare`, `andruids-expansion.powerbond` i trzema podmodami `new-skills-pack` |
| `new-towns-balance` | Balans nowych miast | silnika z forka, `new-skills`, `wog-commanders`, Highlands Town i Ruins (Modern), Tears of Ashan z Cathedral, Warowni, Armaty i Rozszerzenia społeczności z HotA | - |
| `atlantis` | Atlantyda | Atlantis Town (`atlantyda-town`), `wog-commanders` | - |
| `fairy` | Wróżkolandia | Fairy Town (`fairy-town`, odsłona Modern) | - |
| `units-and-spells` | Balans jednostek i czarów | - | `andruids-spell-balance.spellsrange`, `asylum-town.legacy108` |
| `weaker-attack` | Słabszy atak | - | - |
| `uriel-temple` | Świątynia Uriela | Tears of Ashan z podmodem `toa-boss-encounters` | - |
| `four-valleys` | Cztery doliny | silnika z forka | - |
| `polish-texts` | Polskie teksty | - | - |
| `fixes` | Poprawki do innych modów | - | - |
| `fixes.wasp-swarm` | Spowolnienie a Rój os | New-Old Spells+ | - |
| `alt-factory` | Alternatywne ulepszenia Fabryki | HotA, Tears of Ashan, ikon premii z VCMI Extras | - |
| `alt-bulwark` | Alternatywne ulepszenia Warowni | HotA, Tears of Ashan, `new-old-spells-plus` | `tears-of-ashan.toa-dwarven-bulwark` |
| `alt-asylum`, `alt-abyss`, `alt-courtyard`, `alt-preserve`, `alt-forge`, `alt-highlands`, `alt-ruins`, `alt-cathedral`, `alt-atlantis`, `alt-fairy` | Alternatywne ulepszenia: nazwa zamku | Tears of Ashan i moda zamku | - |

Podmod, któremu brakuje potrzebnego moda, gra wyłącza, a reszta działa. Gdy później dodasz brakujący mod,
włącz podmod ręcznie. Dokładne listy są w polach `depends`, `softDepends` i `conflicts` plików `mod.json`.

`atlantis` daje Atlantydzie dowódcę, Syrenę z czarem Osłabienie (bohaterowie obu klas zamku dostają ją zamiast
Fanatyka i Arcymaga), równoważy zamek (droższe siedliska poziomów 3, 4, 5 i 7, Tryton Legionista za 90
z 10 życia, Hippokamp Bojowy za 270, Pradawny Lewiatan z 280 życia) i poprawia kilka polskich tekstów.
Syrena to przerobiona przez `gen.py` kapłanka z podmodu Sanctuary z Tears of Ashan. Podmod może być
wyłączony, ale jego pliki muszą być na dysku.

`atlantis` zmienia też wygląd całego zamku, żeby pasował do grafik z gry. Grafiki jednostek, dowódcy, ekranu
miasta, oblężenia, układanki i miasta na mapie dostają ograniczoną paletę i lekką sepię, tak samo jak drugie
ulepszenia z `alt-atlantis`. Ikony jednostek są wycięte z ich figurek bitewnych na tle miasta. Portrety
bohaterów są jaśniejsze, mają mocniejsze kolory i bliższy kadr. Pliki moda zamku się nie zmieniają.

`fairy` daje dowódcy Wróżek zaawansowaną Fortunę zamiast podstawowej i tłumaczy zamek na polski. Jego
podmod `hotagamebalance` włącza się przy balansie HotA z Fairy Town i poprawia polskie opisy specjalności.

Podmody, które były wcześniej osobnymi modami, mają też w `conflicts` swoje stare wersje.

Wersja dla VCMI 1.7 jest na gałęzi `vcmi-1.7`.

## Alternatywne ulepszenia

`gen.py` tworzy podmody `alt-*` z drugim ulepszeniem jednostek:

| Podmod | Zamek w grze | Nowe jednostki |
|---|---|---|
| `alt-factory` | Fabryka | 8 |
| `alt-bulwark` | Warownia | 7 |
| `alt-asylum` | Azyl | 7 |
| `alt-abyss` | Głębia | 7 |
| `alt-courtyard` | Dwór | 6 |
| `alt-preserve` | Rezerwat | 7 |
| `alt-forge` | Kuźnia | 6 |
| `alt-highlands` | Gród Run | 8 |
| `alt-ruins` | Ruiny | 6 |
| `alt-cathedral` | Katedra | 7 |
| `alt-atlantis` | Atlantyda | 7 |
| `alt-fairy` | Wróżkolandia | 7 |

Dwór, Kuźnia i Ruiny mają mniej, bo na jednym poziomie drugi wybór daje już sam mod zamku.

Grafik z gry i modów w repo nie ma. Generator przekolorowuje grafiki modów zainstalowanych na Twoim
komputerze. Jednostkom Fabryki, Warowni, Azylu, Rezerwatu, Grodu Run, Ruin, Katedry, Atlantydy i Wróżkolandii
dodaje też nowy element (rogi, skrzydła, płomienie): kod jest w `altart`, a części pochodzą z pliku `H3sprite.lod`
Twojej gry, z modów i z jednego zdjęcia na licencji CC0 (`altart/axe.txt`). Portrety części dowódców i Rennera
powstają z wolnych obrazów i zdjęć: źródła i licencje są w `altart/painted/sources.txt`.

`alt-highlands` zmienia też wygląd zwykłego Ognistego gladiatora z modu Highlands Town, żeby było widać
krasnoluda: w walce i na portretach ogień zostaje tylko na cepie, a na mapie ognia nie ma. Statystyki i pliki
tego modu się nie zmieniają.

`alt-asylum` zmienia też wygląd zwykłych Upiorów i Błędnych ogników. Bohater Renner, specjalista od upiorów,
dostaje ikonę specjalności z nowym upiorem i czytelniejszy portret.

## Wymagania

- VCMI 1.8; `hero-growth` i `new-towns-balance` wymagają silnika z forka
  [vcmi-redesigned](https://github.com/Casawir/vcmi-redesigned)
- mody HotA, Tears of Ashan (z modami, których wymaga: VCMI Extras, New Old Spells Plus, Market of Time
  i Reinforcements Spell), Asylum Town (z New Terrains: Stardust), Abyss Town, Courtyard, Preserve i Forge
  w wydaniach dla 1.8 (w Preserve podmod Forest Reborn)
- mody Highlands Town (od 3.06) i Ruins (od 2.0.39), oba w odsłonie Modern, oraz włączony w Tears of Ashan
  podmod Cathedral
- mod [Atlantis Town](https://github.com/Smismas/atlantis-town/tree/vcmi-1.8) (gałąź `vcmi-1.8`) w katalogu
  `atlantyda-town`
- mod [Fairy Town](https://github.com/vcmi-mods/fairy-town) w wydaniu dla 1.8, z włączoną odsłoną Modern
  (wymaga Highlands Terrain z HotA)
- włączone podmody „Dodatkowe ikonki umiejek” w Ruins i „Dźwięki Ashan” w Tears of Ashan
- Tears of Ashan w 1.8 wymaga w HotA wyłączonego menu głównego i włączonych ikon premii Cove
- Python 3 z biblioteką Pillow

## Instalacja

Wykonaj kroki po kolei. `KATALOG_MODS` to katalog `Mods` gry; obok niego musi być katalog `Data`
z plikiem `H3sprite.lod`.

Najpierw zainstaluj w launcherze mody z listy wyżej.

1. Pobierz sześć archiwów i zapisz je pod tymi nazwami w `~/.cache/vcmi-mods-sources` (inny katalog:
   `VCMI_ART_SOURCES`). Z czterech pierwszych `gen.py` bierze obrazki i dźwięki dowódców, z szóstego miasto
   i psy Katedry, i bez nich nic nie zbuduje. Z piątego powstaje w kroku 3 mod `wog-commanders`.

   | Plik | Autor moda |
   |---|---|
   | [`ark-town.zip`](https://github.com/vcmi-mods/ark-town/archive/0709148a11bd578c45658e862890fbba1d73cc58.zip) | Vovan1698 |
   | [`cradle-town.zip`](https://github.com/vcmi-mods/cradle-town/archive/31038efcd430ea71060f5000fbb0ddb2ea012f61.zip) | Vovan1698 |
   | [`kremlin-town.zip`](https://github.com/vcmi-mods/kremlin-town/archive/4b9419ee7621b99a02cb883df47ef4c90cba2d82.zip) | Olegmods.INC i inni |
   | [`nevermore-town.zip`](https://github.com/vcmi-mods/nevermore-town/archive/138c508e60a2a0024f80da4dc92bec15c7aaa3cf.zip) | Vovan1698 |
   | [`wake-of-gods.zip`](https://github.com/vcmi-mods/wake-of-gods/archive/5b852110a7e1c4c988e82c7c7db51f853e7e1889.zip) | WoG Team |
   | [`cathedral-town.zip`](https://github.com/vcmi-mods/cathedral-town/archive/1b2fbde4156fe2e3bfa4d7c442d3e31f08bfaabc.zip) | Ben Yan |

2. Skopiuj katalog `antagarich-reforged` do `KATALOG_MODS`.

3. Dołóż polskie teksty i poprawki w cudzych modach:

       python3 -I local_changes.py KATALOG_MODS

   Skrypt kopiuje teksty z `polskie/`, naprawia szanse strażników świątyni Uriela, dodaje w HotA
   zależność od Przystani, usuwa z Tears of Ashan dźwięki mapy przygody i tworzy mod `wog-commanders`, czyli
   dowódców z Wake of Gods bez reszty tego moda. Można go uruchomić ponownie.

4. Zbuduj podmody `alt-*`. Trwa to od 10 do 30 minut. Krok 2 i 3 muszą być wcześniej, bo skrypt przepisuje
   z nich polskie opisy zdolności.

       VCMI_MODS=KATALOG_MODS python3 -I gen.py

   Bez `VCMI_MODS` skrypt bierze `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods`.

   Skrypt zapisuje też obrazki i dźwięki dowódców, portrety Sylphine, Richmonda i Renee oraz okno ratusza
   Grodu Run w podmodzie `new-towns-balance`, w katalogach `content/sprites/balans` i `content/sounds/balans`.

5. Zbuduj ikony umiejętności i specjalizacji:

       python3 -I ikony/build.py KATALOG_MODS

   Skrypt zapisuje 161 ikon w podmodach `new-skills` i `hero-growth` i niczego nie kasuje. Bez nich oba podmody
   nie mają obrazków. Za pierwszym razem potrzebny jest internet: 85 obrazków z czterech modów
   z [vcmi-mods](https://github.com/vcmi-mods) skrypt pobiera do `~/.cache/vcmi-mods-sources/ikony` (inny katalog:
   `VCMI_ART_SOURCES`). Tych modów nie trzeba instalować. Zdjęcia w `ikony/zdjecia` są na licencji CC0, a źródło
   każdego jest w pliku `.txt` obok niego.

6. Włącz w launcherze `wog-commanders` i pozostałe mody z listy wymagań, a na końcu `antagarich-reforged`.
   W tej kolejności, bo podmod włączony przed modem, którego wymaga, gra wyłącza na stałe.

7. Zacznij nową grę.

Ponowne uruchomienie `gen.py` tworzy mody od nowa i podmienia na końcu, więc nieudane nie zmienia
zainstalowanych.

### Przejście ze starych, osobnych modów

Usuń z `KATALOG_MODS` katalogi `alt-*`, `polish-extra`, `balans-nowych-miast`, `nowe-umiejetnosci`,
`rpg-rozwoj`, `weaker-attack`, `swiatynia-uriela` i `skills-12`, a potem wykonaj instalację od kroku 2. Zapisy gier
ze starymi modami się nie wczytają, więc zacznij nową grę.

## Nowe wersje cudzych modów

    python3 -I apply_updates.py KATALOG_MODS modSettings.json highlands-town=ROZPAKOWANY_KATALOG ...

Skrypt wymienia katalogi modów `hota`, `highlands-town`, `ruins-town` i `tears-of-ashan` na pobrane wersje,
a zachowuje lokalne zmiany: polskie teksty (w `highlands-town` i `ruins-town` także nazwy i opisy
modów), poprawkę Przystani w HotA, strażników świątyni Uriela i usunięte dźwięki. Gdy nowa wersja nie ma
już pliku ze strażnikami, skrypt przerywa i nie rusza tego moda. Aktualizacja w launcherze te zmiany
kasuje. Potem uruchom `gen.py` i zacznij nową grę.

## Słabszy atak

W `weaker-attack` atak ponad obronę celu dodaje 2,5% obrażeń za punkt zamiast 5%, najwyżej +150% zamiast
+300%, więc bitwy trwają dłużej, także z neutralnymi potworami. Podmod nie wymaga generatora ani innych modów.
Przy wczytywaniu zapisu gry rozpoczętej bez niego gra zapyta, czy użyć modów z zapisu.

## Rozwój RPG

`hero-growth` wymaga silnika z forka.

- Przy awansie wybierasz cechę główną i dowolną umiejętność dostępną dla klasy bohatera.
- Bohater startuje bez umiejętności i sam je dobierasz. Liczbę umiejętności ogranicza tylko poziom.
- Od 8. poziomu bohater co 8 poziomów dobiera specjalizację.
- Arcymag jest dostępny od 24. poziomu i rzuca dwa czary w rundzie. Od premii do obrażeń, leczenia i wskrzeszania jego
  czarów odejmuje się 35 punktów procentowych: bez premii działają o 35% słabiej. Drugi czar z obrażeniami w rundzie
  zadaje ich jeszcze o połowę mniej.
- Finanse dają 125, 250 i 500 złota dziennie, a specjalizacja Skarbnik 500.
- W bitwie każdy bohater może zamiast czaru uderzyć oddział wroga i wydawać rozkazy.
- W pierwszej rundzie bitwy czary bohaterów zadają połowę obrażeń.
- Echo czaru nie powtarza Armagedonu.

## Nowe umiejętności

`new-skills` dodaje 16 umiejętności pobocznych: Zastraszanie, Zły urok, Anatomia, Uderzenie,
Zwinność, Natarcie, Zemsta, Unik, Sztuka wojenna, Szkolenie czempiona, Szkolenie elitarne, Tłumienie,
Siła magii, Elektromancja, Więź Mocy i Rezerwy many. Ustawia też szansę pecha na 1/24, 2/24 i 3/24 przy
szczęściu -1, -2 i -3, także z włączonym Tears of Ashan.

Siła magii zmniejsza odporność wrogich oddziałów na magię o 6%, 12% albo 18% jej wartości: na poziomie mistrzowskim
z 50% zostaje 41%.

Atakujący nie może uciec ani się poddać w 1. rundzie po swoim czarze, gdy wróg ma bohatera. Po
Elektromancji działa to tylko na silniku z forka.

Ruins ma podobną umiejętność, Zwody. `new-towns-balance` ją chowa, a bez tego podmodu w grze są obie.

## Balans nowych miast

`new-towns-balance` zmienia mody Highlands Town (Gród Run), Ruins, Cathedral i Warownię z HotA, nie
ruszając ich plików. Silnik musi być z forka (zaklęcia płatne surowcami).

- Gród Run i Warownia mają te same runy: Runoznawstwo (poziomy run w walce) i Magię runiczną
  (12 zaklęć run, w tym leczenia i szybkości). Za runę płaci się surowcami zamiast maną, a rzucenie
  liczy się jako czar bohatera w turze. Runy kosztują od 1 do 3 sztuk każdego potrzebnego surowca. Kamieni
  runicznych i ich sklepu nie ma.
- W Grodzie Run Magii runicznej uczy Dom magii runicznej, a runiczne świątynie dają po 1 startowym
  poziomie run, w granicach Runoznawstwa.
- Runy wskrzeszenia przywracają mniej zdrowia (Moc x 50 zamiast x 100), a Runy smoka
  dodają obronę tak, jak mówi ich opis.
- Runy szału: wrogowie obok celu dostają połowę obrażeń. Runy szału i berserkera zużywa tylko własny atak oddziału,
  a nie odwet ani atak wroga.
- Fala śmierci rani wszystkie jednostki obu stron oprócz nieumarłych i machin wojennych. Tears of Ashan ogranicza ją do wrogów. Fala, którą
  przed atakiem rzuca Banshee, alternatywna jednostka Nekropolii z Tears of Ashan, rani tylko wrogów.
- Amazonki i Walkirie rzucają Boską siłę tylko na siebie.
- Specjaliści od jednostek w Grodzie Run dostają tyle co w innych zamkach (20%, przy 1. poziomie 10%).
- Ruiny: droższe siedliska, Zaostrzone pale dają +1 Wendigo tygodniowo (zamiast +2), a Unik pochodzi
  z `new-skills`.
- Katedra ma z moda Cathedral Town (Ben Yan) ekran miasta, na 1. poziomie Tropicieli i Straże zamiast
  Chłopów i Poborowych oraz trzy budynki: Stanowisko darowizn (350 złota dziennie), Stanowisko zbawienia
  (jego ulepszenie, +2 szczęścia obrońcom) i Kaplicę konfesjonalną (+1 morale obrońcom). Jest też z
  niego Chór: +2 do tygodniowego przyrostu Akolitów, Adeptów i Egzorcystów. Biczownik znika z miasta.
  Straż ma też alternatywne ulepszenie, Ogara inkwizycji: szybkość 8, szarża i nieuchwytność, za to
  słabsza obrona i zdrowie, bez choroby.
  Bohaterowie zaczynają z 5–8 psami zamiast 30–40 Chłopów. Gry zapisane wcześniej się wczytują: Chłopi i
  Poborowi zostają w armiach, a w istniejącej Katedrze wybudowane siedlisko daje od razu psy (wymaga
  silnika z forka). Siedlisko Ogarów inkwizycji w takiej grze powstaje dopiero po postawieniu w tym
  mieście kolejnego budynku. Samego moda Cathedral Town nie instaluj.
- Katedra: Akolita, Adept, Mroczny Paladyn i Mroczny Templariusz rzucają Modlitwę i Boską siłę na poziomie
  podstawowym, czyli na jeden oddział, a przyrost Adepta i Egzorcysty to 3 tygodniowo.
- Dowódcy: Kamienna skóra w Grodzie Run, Spowolnienie i Przyspieszenie w Ruinach, a w Katedrze nowy
  dowódca (Spowiednik) zamiast zwykłego oddziału. Demon snów z Azylu rzuca Żądzę krwi na poziomie
  zaawansowanym na jeden oddział, a nie na całą armię.
- W Grodzie Run jest nowa bohaterka, Sylphine: piromantka z Lodowym pociskiem w księdze i specjalnością Śnieżne
  sokoły (taką samą jak Richmond). Umiejętności startowe wybiera się jej tak jak innym bohaterom. Mod Highlands Town
  ma jej opis i portret, ale samej bohaterki nie.
- Portrety Richmonda i Renee nie mają już przezroczystych dziur (poprawia je `gen.py`).
- Pasek w ratuszu Grodu Run ma kolor gracza (obrazek przerabia `gen.py`).
- Melisa i Cordelia dają 10% Tarczy ognia, Zemsta Elisabeth dotyczy tylko Oprawców i ich ulepszeń.
- Opancerzone działo kosztuje 3000 zamiast 6000.
- Mroczny Templariusz i Kapłan rzucają własne, słabsze Święte słowo: na poziomie mistrzowskim Moc x 30 + 20
  zamiast + 100, a każda jednostka ma 30% mocy. Czar bohatera się nie zmienia. Doppelsoldner ma 250 życia
  zamiast 275.
- Pierwsza pomoc działa jak w opisie w grze. Namiot leczy 75–100 zdrowia (podstawowa), 5 za poziom bohatera
  (zaawansowana, od 21. poziomu losowo od 100) albo 8 za poziom bohatera (mistrzowska, od 19. poziomu losowo
  od 150), a od zaawansowanej przywraca też poległych w oddziale.
- Sztuka wojenna: namiot leczy do 75, 100 albo 125, katapulta strzela o poziom słabiej niż z Balistyką tego
  samego poziomu, a dodatkowy strzał balisty jest od poziomu zaawansowanego.
- Rion, Gem i Verdish zaczynają z namiotem medyka zamiast drugiego oddziału (z 88% szansą, jak każdy drugi
  oddział). Specjalność Myry daje też +1% zdrowia za poziom bohatera, gdy ma namiot.

### Dowódcy z własnym wyglądem

`gen.py` składa obrazki i dźwięki dowódców, którzy wyglądali jak zwykła jednostka albo nie pasowali do swojego
zamku. Statystyki, umiejętności i czary dowódców z tej tabeli się nie zmieniają, poza Ruinami, Katedrą, Grodem Run
i Azylem opisanymi wyżej oraz Białą Damą: jej Ożywienie ma moc 5 (około 280 zdrowia zamiast 80) i rzuca najwyżej 2 czary na bitwę, choćby
rozwinęła magię.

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

Podmody z tabeli nie muszą być włączone, wystarczy, że są zainstalowane. Postacie z `ark-town`,
`cradle-town`, `kremlin-town` i `nevermore-town` skrypt bierze z archiwów z kroku 1 instalacji.

## Balans jednostek i czarów

Gdy brakuje HotA, Preserve albo Tears of Ashan, zmiany pozostałych jednostek i czarów z `units-and-spells` zostają.

- Przyrost na tydzień, razem z ulepszeniami, także alternatywnymi: Ogr w Twierdzy 5 zamiast 4, Śnieżny elf
  w Warowni 6 zamiast 7, Koziorożec w Warowni 8 zamiast 9, Demon w Inferno 5 zamiast 4, Rok w Twierdzy 4 zamiast 3,
  Gryf w Zamku 6 zamiast 7, Zjawa w Nekropolii 8 zamiast 7, Pegaz w Bastionie 4 zamiast 5, a w Rezerwacie
  (Forest Reborn) Osorośl 5 zamiast 4 i Tygrys 8 zamiast 7.
- Wrota Żywiołów nie mają Sanktuarium popiołu z HotA, więc miasto z zamkiem daje 2 Feniksy na tydzień zamiast 3. Feniks
  i Święty feniks kosztują 3500 złota zamiast 4000.
- Drzewiec szaman z Tears of Ashan wskrzesza jednym czarem 10 zdrowia zamiast 25. Oddział wskrzesza tyle razy więcej,
  ilu liczy szamanów.
- Deszcz meteorów Piekielnych pomiotów z Tears of Ashan ma 25% mocy zamiast 50%.
- Przyśpieszenie i Spowolnienie na poziomie mistrzowskim działają na całą armię i kosztują 12 many zamiast 5.
  Na niższych poziomach koszt się nie zmienia.
- Armagedon zadaje 35 obrażeń za punkt Mocy. W Tears of Ashan to 50, a w HotA 40.
- Władca Marionetek działa najwyżej 2 rundy, a spowolnienie kończy się razem z przejęciem oddziału. Nie działa
  na jednostki odporne na Hipnozę.
- Złowroga klątwa z Azylu działa najwyżej 3 rundy, a na poziomie mistrzowskim obejmuje 7 heksów zamiast 19.

## Świątynia Uriela

`uriel-temple` zmienia strażników i nagrodę świątyni z podmodu `toa-boss-encounters` w Tears of Ashan. Broni jej Uriel
ze Strzelcem i Pretorianinem. Zwycięzca dostaje Strzelca Uriela do armii, jeden z dziesięciu złożonych artefaktów
i 30 000 złota.

## Cztery doliny

`four-valleys` dodaje szablon mapy losowej dla 8 graczy, od rozmiaru L, bez wody. Wybierasz go przy tworzeniu mapy.

- Ze strefy zamku prowadzi jedno wyjście, do doliny wspólnej z sąsiadem. Pary: czerwony i niebieski, brązowy
  i zielony, pomarańczowy i fioletowy, turkusowy i różowy.
- Doliny czerwonego, niebieskiego, brązowego i zielonego łączy jedno pogranicze, a doliny pozostałej czwórki drugie.
  Między pograniczami leży skarbiec ze Świątynią Uriela (gdy jest włączony `toa-boss-encounters`), dwoma miastami
  i czterema kopalniami złota.
- Każda następna brama ma silniejszych strażników i prowadzi do bogatszej krainy. Do każdego miasta prowadzi droga.
- Strażnicy są o 75% silniejsi niż w zwykłym szablonie. Na silniku bez forka mają zwykłą siłę.
- W jednej strefie większość budynków powtarza się najwyżej dwa razy.

## Flankowanie i atak w plecy

To zmiana silnika, a nie mod. Trzeba zbudować samemu forka
[vcmi-redesigned](https://github.com/Casawir/vcmi-redesigned). Forka wymagają też `hero-growth`
i `new-towns-balance`. Alternatywne ulepszenia, Nowe umiejętności, Balans jednostek
i czarów i Słabszy atak działają bez niego, ale limit rund Władcy Marionetek i Złowrogiej klątwy działa tylko
na silniku z forka.

Gałąź `main` silnika ma też atak okazyjny i dwie odporności, które `gen.py` daje części
alternatywnych jednostek:

- nieuchwytność (bez ataku okazyjnego): Tancerka jadu, Karmazynowa Modliszka, Wilk stadny,
  Szponiasta ornia, Wysysacz krwi, Sabotażysta, Sokół płomienny, Jadowity kuroliszek, Tryton harcownik
- czujność (bez premii za atak w plecy i flankowanie): Pawężnik niezłomny, Krab rafowy, Krwawa
  ośmiornica, Żelazny Homunkul, Pancernik bastionowy, Automat strażniczy, Huskarl, Omszały kolos,
  Rycerz pokutny, Pretorianin zwierciadlany

## Balans

- `balance.py` porównuje w symulacji walk każde nowe ulepszenie ze standardowym.
- `towns.py` porównuje armie dwudziestu jeden zamków, z kosztami, przyrostem i umiejętnościami bohaterów.

Oba liczą obrażenia tak jak przy włączonym `weaker-attack`, a zmiany jednostek biorą też
z `new-towns-balance`, `units-and-spells` i `atlantis` (`towns.py` także koszty siedlisk). To uproszczony model,
więc wyniki nie zastępują rozegrania partii.

`core-creatures/`, `core-factions/` i `core-heroclasses.json` to kopie konfiguracji z
[VCMI](https://github.com/vcmi/vcmi) na licencji GPL 2.0 lub nowszej.
