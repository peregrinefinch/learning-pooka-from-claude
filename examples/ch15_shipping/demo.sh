#!/bin/sh
# Chapter 13: what only shows outside `pooka run`. Run from this folder.
set -u
here=$(pwd)

echo "== 4.1 relative path and priv directory, run from /tmp"
pooka export escript >/dev/null 2>&1
(cd /tmp && "$here/build/ch15_shipping")
pooka export shipment >/dev/null 2>&1
(cd /tmp && "$here/build/shipment/entrypoint.sh" run)

echo "== 4.2 a dev dependency in src"
cd "$here/devdep"
pooka run >/dev/null 2>&1 && echo "pooka run: works"
if pooka build --target prod >/dev/null 2>&1; then
  echo "production build: works"
else
  echo "production build: fails (poke is a dev dependency)"
fi
