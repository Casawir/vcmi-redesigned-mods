# Mods for the vcmi-redesigned fork

See `README.md` for what each mod does.

- `gen.py` recolours graphics of mods installed on the machine, so no pictures are committed. Never add game or mod art to this repository.
- `gen.py` reads and writes `~/.var/app/eu.vcmi.VCMI/data/vcmi/Mods`. The installed 1.8 game loads mods from `~/.local/share/vcmi-1.8/data/vcmi/Mods`, so after a run either copy the `alt-*` mods there or change `MODS` first.
- A run deletes the `alt-*` mods and creates them again: make changes in `gen.py`, not in the installed mods.
- Judge balance with `balance.py` and `towns.py`, comparing against the other towns and counting cost, growth and hero skills. They are simplified models; a played game still decides.
- Unit and ability names the players see are Polish. Check them in the game, not only in the JSON.
- `main` is for VCMI 1.8, `vcmi-1.7` for 1.7. No merge commits. Push only when asked.
- Ask before running anything while the game is open: compare `/proc/<pid>/exe` with `~/.local/share/vcmi-1.8/app`.
