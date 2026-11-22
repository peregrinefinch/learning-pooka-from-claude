#!/usr/bin/env python3
"""Check the Pooka code blocks in md/.

A block that appears line for line in its chapter's example project
(examples/chNN_*) is checked there: tools/check.sh compiles and tests it.
A block with "..." in it is an abridged excerpt and is skipped. Every other
block must compile on its own. A block that is a whole module compiles as it is. A block of declarations
(functions, classes, actors, enums, interfaces, externals, imports) is
compiled with the imports it appears to use. A block of statements is a
fragment: it is skipped, because it only makes sense beside the example it
was taken from (and that example is tested by tools/check.sh).

    python3 tools/check_snippets.py
"""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent
ALIASES = {
    "list": "pooka/list", "string": "pooka/string", "int": "pooka/int", "float": "pooka/float",
    "bit_array": "pooka/bit_array", "result": "pooka/result", "option": "pooka/option",
    "dict": "pooka/dict", "set": "pooka/set", "file": "pooka/file", "env": "pooka/env",
    "io": "pooka/io", "otp": "pooka/otp", "supervisor": "pooka/otp/supervisor",
    "ets": "pooka/otp/ets", "statem": "pooka/otp/statem", "should": "poke/should",
    "property": "poke/property", "generator": "poke/generator",
}
DECLARATION = re.compile(r"^(module |import |external |class |actor |enum |interface |test |[a-z_][a-z0-9_]*\(.*\)( -> .*)? \{)", re.M)

def blocks():
    for path in sorted((root / "md").glob("*.md")):
        for number, block in enumerate(re.findall(r"```pooka\n(.*?)```", path.read_text(), re.S)):
            yield path.name, number, block

def prepare(block):
    first = next((line for line in block.splitlines() if line.strip() and not line.startswith("//")), "")
    if not DECLARATION.match(first):
        return None
    if first.startswith("module "):
        return block
    imported = set(re.findall(r"^import ([\w/]+)", block, re.M))
    lines = []
    for alias, module in ALIASES.items():
        if re.search(r"\b%s\." % alias, block) and module not in imported and not re.search(r"\bas %s\b" % alias, block):
            lines.append(f"import {module}")
    return "\n".join(lines) + "\n" + block

def lines_of(text):
    return [line.strip() for line in text.splitlines() if line.strip()]

def in_example(name, block):
    wanted = lines_of(block)
    for project in (root / "examples").glob(f"ch{name[:2]}_*"):
        for source in list(project.rglob("*.pooka")):
            if "build" in source.parts:
                continue
            have = lines_of(source.read_text())
            for start in range(len(have) - len(wanted) + 1):
                if have[start:start + len(wanted)] == wanted:
                    return True
    return False

def main():
    work = Path(tempfile.mkdtemp(prefix="snippets-"))
    (work / "src").mkdir(); (work / "test").mkdir()
    (work / "pooka.toml").write_text('name = "snippets"\nversion = "1.0.0"\n\n[dependencies]\npooka_stdlib = ">= 0.4.0 and < 1.0.0"\npooka_otp = ">= 1.2.0 and < 2.0.0"\npoke = ">= 1.0.0 and < 2.0.0"\n')
    failures = checked = skipped = 0
    from_examples = 0
    for name, number, block in blocks():
        if "..." in block:
            skipped += 1
            continue
        if in_example(name, block):
            from_examples += 1
            continue
        source = prepare(block)
        if source is None:
            skipped += 1
            continue
        checked += 1
        module = f"s{name[:2]}_{number}"
        source = re.sub(r"^module \w+", f"module {module}", source, count=1, flags=re.M)
        if not source.lstrip().startswith("module"):
            source = f"module {module}\n\n" + source
        is_test = re.search(r'^test (skip )?"', source, re.M)
        folder = work / ("test" if is_test else "src")
        target = folder / (f"{module}.spec.pooka" if is_test else f"{module}.pooka")
        for old in list(work.glob("src/*")) + list(work.glob("test/*")):
            old.unlink()
        target.write_text(source)
        command = ["pooka", "test"] if is_test else ["pooka", "build"]
        out = subprocess.run(command, cwd=work, capture_output=True, text=True, env={**__import__("os").environ, "NO_COLOR": "1"})
        text = out.stdout + out.stderr
        errors = [line for line in text.splitlines() if line.startswith("error")]
        if "// Rejected by Pooka" in block:
            # Shown because the compiler refuses it: check that it still does.
            if errors:
                print(f"ok   {name} block {number} (rejected, as the text says)")
            else:
                failures += 1
                print(f"FAIL {name} block {number}: now compiles; update the text")
            continue
        if errors:
            failures += 1
            print(f"FAIL {name} block {number}: {errors[0]}")
            detail = re.search(r"^error.*?(?=^\S|\Z)", text, re.M | re.S)
            print("     " + (detail.group(0)[:600] if detail else "").replace("\n", "\n     "))
        else:
            print(f"ok   {name} block {number}")
    print(f"{from_examples} found in the examples, {checked} compiled, {skipped} fragments skipped, {failures} failed")
    shutil.rmtree(work)
    sys.exit(1 if failures else 0)

main()
