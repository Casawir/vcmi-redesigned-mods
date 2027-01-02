# Mods for the vcmi-redesigned fork

One mod, `antagarich-reforged`, with a submod for each part in `antagarich-reforged/mods/`. See `README.md` for what each one does.

- `gen.py` builds the `alt-*` submods, and `ikony/build.py` the icons, into the Mods directory only. Everything else is in git.
- A submod's id is `antagarich-reforged.<directory>`. Text keys and references to its objects use the whole id.
- Fill the dependency lists from what the files change, not from memory. `depends`: the submod breaks, or loses sounds or icons, without that mod. `softDepends`: that mod changes the same value and ours must win. `conflicts`: the same skill, the same limit, or opposite balance values.
- No soft dependency may go back to its owner in a circle: the game then loads none of the mods in it.
- The game writes `false` into `modSettings.json` for a submod whose dependency is missing. It stays off after the dependency is installed.
- `polish-texts` must not have the type `Translation`: the game would switch it off for good when started in another language.
- `gen.py` recolours graphics of mods installed on the machine, so no pictures are committed. Never add game or mod art to this repository.
- Exception, decided by the user on 2027-01-02: `smoczy-zamek/` and `katedra-chimery/` are committed with their art, each with a `NOTICE.md`. The rule still holds for everything else.
- `gen.py` reads and writes `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods` unless `VCMI_MODS` is set. The installed 1.8 game loads `~/.local/share/vcmi-1.8/data/vcmi/Mods`.
- Build on a copy: `VCMI_MODS=<copy>/Mods`, with `<copy>/Data` linking the game data. Compare the copy with the installed mods and copy over only what should change. A run can take over 10 minutes, so start it in the background.
- The commanders are built from the archives in `~/.cache/vcmi-mods-sources`. Keep that folder.
- When the game checks a mod's files, the mod sees only its own and those of its hard dependencies. A file from a soft dependency has to be copied into the mod, as `altart/commanders.py` does with sounds.
- A run rebuilds the `alt-*` submods and swaps them in at the end: make changes in `gen.py`, not in the installed mods.
- Judge balance with `balance.py` and `towns.py`, comparing against the other towns and counting cost, growth and hero skills. They are simplified models; a played game still decides.
- Against the units of the other towns an alternative unit should do as well as the upgraded unit it replaces, within -5% to +5%. Measure a changed value in test battles: one calculated at 5% measured 1%.
- Unit and ability names the players see are Polish. Check them in the game, not only in the JSON.
- `main` is for VCMI 1.8, `vcmi-1.7` for 1.7. No merge commits. Push only when asked.
- Ask before running anything while the game is open: compare `/proc/<pid>/exe` with `~/.local/share/vcmi-1.8/app`.
