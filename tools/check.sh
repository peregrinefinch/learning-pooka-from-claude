#!/bin/sh
# Run every chapter's examples: each project's tests, then chapter 15's demo.
# A failing test means either the book or the compiler changed: look at it.
#   tools/check.sh            all chapters
#   tools/check.sh ch06       the chapters whose folder starts with ch06
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
pattern=${1:-ch}
failed=0
pooka --version
for project in "$root"/examples/"$pattern"*/; do
  name=$(basename "$project")
  printf '%-20s ' "$name"
  if out=$(cd "$project" && NO_COLOR=1 pooka test 2>&1); then
    echo "$out" | grep -E "tests, " | tr -s ' '
    if echo "$out" | grep -q "^warning"; then
      echo "$out" | grep -E "^warning" | sort | uniq -c | sed 's/^/                     /'
    fi
  else
    failed=1
    echo "FAILED"
    echo "$out" | grep -E "^error|✗" -A6 | sed 's/^/    /'
  fi
done
if [ -x "$root/examples/ch15_shipping/demo.sh" ] && [ "$pattern" = ch ] || [ "$pattern" = ch15 ]; then
  echo "--- ch15_shipping/demo.sh"
  (cd "$root/examples/ch15_shipping" && ./demo.sh) | sed 's/^/    /'
fi
exit $failed
