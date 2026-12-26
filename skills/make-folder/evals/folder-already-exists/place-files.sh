#!/usr/bin/env bash
# Builds the invented company folder in the current directory and indexes it.
set -eu
repo="$(cd "$(dirname "$0")/../../../.." && pwd)"
tmp="$(mktemp -d)"
python3 "$repo/benchmark/generate.py" "$tmp" > /dev/null
cp -Rp "$tmp/messy/." .
mkdir -p agent/notes
printf -- '---\ntype: Note\ntitle: Finch Brewery\ndescription: What we have learned about working with Finch Brewery.\n---\n\n- Greta prefers calls to email.\n' > agent/notes/finch-brewery.md
python3 "$repo/scripts/folders.py" init . > /dev/null
rm -r "$tmp"
