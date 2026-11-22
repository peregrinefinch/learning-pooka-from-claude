#!/bin/sh
# Builds pdf/<chapter>.pdf for every chapter and pdf/Learning-Pooka-from-Claude.pdf
# for the whole book. Needs pandoc (3.x) and Google Chrome or Chromium.
# Pooka code is highlighted with tools/pooka.xml.
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
tools="$root/tools"
build="$root/build"
pdf="$root/pdf"
mkdir -p "$build" "$pdf"

chrome=${CHROME:-}
if [ -z "$chrome" ]; then
  for candidate in \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "$(command -v google-chrome || true)" \
    "$(command -v chromium || true)" \
    "$(command -v chromium-browser || true)"; do
    if [ -n "$candidate" ] && [ -x "$candidate" ]; then chrome=$candidate; break; fi
  done
fi
[ -n "$chrome" ] || { echo "Chrome or Chromium not found; set CHROME" >&2; exit 1; }

to_html() { # <input.md> <output.html> [extra pandoc args]
  input=$1 output=$2; shift 2
  pandoc "$input" --from markdown --to html5 --standalone --embed-resources \
    --syntax-definition "$tools/pooka.xml" --syntax-highlighting kate \
    --lua-filter "$tools/links.lua" --css "$tools/book.css" --metadata lang=en "$@" -o "$output"
}

to_pdf() { # <input.html> <output.pdf>
  "$chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="$2" "file://$1" 2>/dev/null
}

for md in "$root"/md/[0-9][0-9]-*.md; do
  name=$(basename "$md" .md)
  to_html "$md" "$build/$name.html"
  to_pdf "$build/$name.html" "$pdf/$name.pdf"
  echo "pdf/$name.pdf"
done

python3 "$tools/build_book.py" "$build/book.md"
to_html "$build/book.md" "$build/book.html" --toc --toc-depth=1 \
  --metadata toc-title="Contents" --metadata whole-book=true
to_pdf "$build/book.html" "$pdf/Learning-Pooka-from-Claude.pdf"
echo "pdf/Learning-Pooka-from-Claude.pdf"
