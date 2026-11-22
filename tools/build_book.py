#!/usr/bin/env python3
"""Join md/*.md into one markdown file for the whole-book PDF.

Each chapter's front matter becomes a level-1 heading (the chapter name)
and an italic subtitle line; its sections stay level 2.
Usage: build_book.py <out.md>
"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1])

parts = [
    "---",
    'title: "Learning Pooka from Claude"',
    'subtitle: "A readable companion to the Pooka docs · checked against Pooka 0.3.3 and pooka_otp 1.2.0 · Nov 22, 2026"',
    "---",
    "",
]

for path in sorted((root / "md").glob("[0-9][0-9]-*.md")):
    text = path.read_text()
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        sys.exit(f"{path.name}: no front matter")
    meta = dict(
        re.match(r'(\w+): "(.*)"', line).groups()
        for line in match.group(1).splitlines()
    )
    name = meta["title"].split(" — ")[0]
    number = path.name[:2]
    heading = name if number == "00" else f"{int(number)}. {name}"
    body = text[match.end():].strip()
    anchor = path.stem.lower()
    parts += [
        f"# {heading} {{#{anchor} .chapter}}",
        "",
        f"::: chapter-subtitle\n{meta['subtitle']}\n:::",
        "",
        body,
        "",
    ]

out.write_text("\n".join(parts))
