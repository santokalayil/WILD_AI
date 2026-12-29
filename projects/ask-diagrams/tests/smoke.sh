#!/usr/bin/env bash
# Builds every diagram into a temporary folder and checks the SVGs. Needs no other project.
set -euo pipefail
cd "$(dirname "$0")/.."

fail() { echo "FAIL: $1" >&2; exit 1; }
out="$(mktemp -d)"; trap 'rm -rf "$out"' EXIT

./build.sh "$out" > /dev/null

for src in src/*.mmd src/*.jsx; do
  name="$(basename "${src%.*}")"
  svg="$out/$name.svg"
  [ -s "$svg" ] || fail "$name.svg was not written"
  grep -q "<svg" "$svg" || fail "$name.svg is not an SVG"
  grep -q "<text" "$svg" || fail "$name.svg has no text"
  grep -q "system-ui" "$svg" || fail "$name.svg has no font fallback"
  [ -z "$(tail -c1 "$svg")" ] || fail "$name.svg does not end with a newline"
done

# The flagged image-size 1.x (pulled in by pptxgenjs) must stay overridden; see README, Known limits.
if npm ls image-size --all 2>/dev/null | grep -q "image-size@1\."; then fail "an image-size 1.x is installed again; the package.json override is not applied"; fi

# The build must write only where it was told to.
[ "$(ls "$out" | grep -vc '\.svg$')" = "0" ] || fail "build left other files in the output folder"

# It needs an output folder, so it cannot write into another project by accident.
if ./build.sh > /dev/null 2>&1; then fail "build.sh ran without an output folder"; fi

# Each source must give exactly one SVG.
[ "$(ls "$out" | wc -l | tr -d ' ')" = "$(ls src/*.mmd src/*.jsx | wc -l | tr -d ' ')" ] || fail "number of SVGs does not match number of sources"

echo "ok: $(ls "$out" | wc -l | tr -d ' ') diagram(s) built"
