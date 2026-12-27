# Mods for the vcmi-redesigned fork

See `README.md` for what each mod does.

- `gen.py` recolours graphics of mods installed on the machine, so no pictures are committed. Never add game or mod art to this repository.
- `gen.py` reads and writes `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods` unless `VCMI_MODS` is set. The installed 1.8 game loads `~/.local/share/vcmi-1.8/data/vcmi/Mods`.
- Build on a copy: `VCMI_MODS=<copy>/Mods`, with `<copy>/Data` linking the game data. Compare the copy with the installed mods and copy over only what should change. A run can take over 10 minutes, so start it in the background.
- The commanders are built from the archives in `~/.cache/vcmi-mods-sources`. Keep that folder.
- When the game checks a mod's files, the mod sees only its own and those of its hard dependencies. A file from a soft dependency has to be copied into the mod, as `altart/commanders.py` does with sounds.
- A run rebuilds the `alt-*` mods and swaps them in at the end: make changes in `gen.py`, not in the installed mods.
- Judge balance with `balance.py` and `towns.py`, comparing against the other towns and counting cost, growth and hero skills. They are simplified models; a played game still decides.
- An alternative unit should be about 5% stronger than the upgraded unit it replaces, and stay within 0-10%. Measure a changed value in test battles: one calculated at 5% measured 1%.
- Unit and ability names the players see are Polish. Check them in the game, not only in the JSON.
- `main` is for VCMI 1.8, `vcmi-1.7` for 1.7. No merge commits. Push only when asked.
- Ask before running anything while the game is open: compare `/proc/<pid>/exe` with `~/.local/share/vcmi-1.8/app`.
