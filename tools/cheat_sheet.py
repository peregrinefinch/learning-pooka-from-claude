#!/usr/bin/env python3
"""Collect every chapter's review checklist into md/16-Review-Cheat-Sheet.md.

Run after editing a checklist: python3 tools/cheat_sheet.py
"""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
chapters = sorted(p for p in (root / "md").glob("[0-1][0-9]-*.md") if p.name[:2] not in ("00", "16"))
out = ['''---
title: "Review Cheat Sheet — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 16 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

Every chapter's review checklist in one place. Run generated Pooka code past
it before accepting it; each line links back to the chapter that explains it,
and each chapter's `examples/` project shows the failure it prevents.

''']
for path in chapters:
    text = path.read_text()
    title = re.search(r'^title: "(.*?) —', text, re.M).group(1)
    number = int(path.name[:2])
    items = re.findall(r"^- ☐ (.*(?:\n  .*)*)", text, re.M)
    out.append(f"## {number}. [{title}]({path.name})\n\n")
    for item in items:
        out.append("- ☐ " + " ".join(line.strip() for line in item.splitlines()) + "\n")
    out.append("\n")
out.append('''## Before accepting generated code

- ☐ Every claim the assistant makes about runtime behaviour is checked
  against the sources, or against a test like those in `examples/`
- ☐ There is a test for the failure path, not only the happy path
- ☐ `tools/check.sh` (or the project's own suite) passes on the Pooka version
  you ship with
''')
(root / "md" / "16-Review-Cheat-Sheet.md").write_text("".join(out))
print("wrote", sum(1 for line in "".join(out).splitlines() if line.startswith("- ☐")), "items")
