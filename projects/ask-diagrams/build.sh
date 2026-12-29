#!/usr/bin/env bash
# Draws every diagram in src/ with OpenPencil and writes <name>.svg into an output folder.
#   src/<name>.mmd  a Mermaid flowchart, imported with OpenPencil's import_mermaid tool
#   src/<name>.jsx  OpenPencil design JSX (Frame, Text, ...), drawn with its render tool
# Usage: ./build.sh <output-folder>
# The output folder is required, so this project never writes into another project by itself.
set -euo pipefail
cd "$(dirname "$0")"

[ $# -eq 1 ] || { echo "usage: ./build.sh <output-folder>" >&2; exit 2; }
out="$(mkdir -p "$1" && cd "$1" && pwd)"
here="$PWD"

[ -x node_modules/.bin/openpencil ] || npm install --no-audit --no-fund
op="$here/node_modules/.bin/openpencil"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export OPENPENCIL_MCP_ROOT="$work"   # the tool may only touch this scratch folder

for src in "$here"/src/*.mmd "$here"/src/*.jsx; do
  file="$(basename "$src")"
  name="${file%.*}"
  case "$file" in
    *.mmd) tool=import_mermaid; field=mermaid ;;
    *.jsx) tool=render;         field=jsx ;;
  esac
  cp "$src" "$work/$file"
  (
    cd "$work"
    # A headless run needs a document to start from; a tiny HTML file makes an empty one.
    echo '<div style="width:1px;height:1px"></div>' > blank.html
    "$op" import blank.html -o "$name.fig" > /dev/null 2>&1
    args="$(python3 -c 'import json,sys; print(json.dumps({sys.argv[2]: open(sys.argv[1]).read()}))' "$file" "$field")"
    "$op" tool call "$tool" "$name.fig" --args "$args" --write > /dev/null
    "$op" export "$name.fig" -f svg -o "$out/$name.svg" > /dev/null
  )
  # The SVG names the Inter font, which a browser may not have: add fallbacks so text stays sans-serif.
  # It also ends the file with a newline, which the repo's end-of-file check expects.
  python3 - "$out/$name.svg" <<'PY'
import sys
path = sys.argv[1]
svg = open(path).read().replace('font-family="Inter"', 'font-family="Inter, system-ui, -apple-system, sans-serif"')
open(path, "w").write(svg.rstrip("\n") + "\n")
PY
  echo "built $out/$name.svg"
done
