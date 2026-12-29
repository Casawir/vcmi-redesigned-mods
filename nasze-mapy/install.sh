#!/bin/sh
# Copies the four ready-made maps from their map mods into Maps/Nasze, each with the file of our additions.
# usage: install.sh [VCMI data directory]
set -eu
data=${1:-"$HOME/.local/share/vcmi-1.8/data/vcmi"}
here=$(dirname "$(readlink -f "$0")")
mkdir -p "$data/Maps/Nasze"

for additions in "$here"/*.additions.json; do
	map=$(basename "$additions" .additions.json)
	source=$(find "$data/Mods/mighty-heroes-iii" "$data/Mods/kartenarchiv" -name "$map.h3m" -print -quit)
	if [ -z "$source" ]; then
		echo "missing map $map: install the mods Mighty Heroes III and German Map Pack" >&2
		exit 1
	fi
	cp "$source" "$additions" "$data/Maps/Nasze/"
	echo "$map"
done
