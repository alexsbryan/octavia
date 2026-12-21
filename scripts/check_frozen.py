#!/usr/bin/env python3
"""Frozen material stays frozen: vectors byte for byte, the canon profile's original acceptance law unchanged."""
import hashlib
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent.parent


def pinned(source):
    """Each `<sha256>  <name>` line of a SOURCE file, by name."""
    lines = [l.split() for l in source.read_text().splitlines()]
    return {l[1]: l[0] for l in lines if len(l) == 2 and len(l[0]) == 64}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def formatted(text):
    # As Eudoxia's scripts/check_contract.py: only the profile's import path may differ, and formatting.
    canonical_import = "use common::canonical::{self as canon, Binding, Identity};\n"
    if canonical_import in text:
        text = text.replace(canonical_import, "", 1)
        text = text.replace("use eudoxia::*;", "use eudoxia::{canon::{self, Binding, Identity}, *};", 1)
    run = subprocess.run(["rustfmt", "--edition", "2024", "--emit", "stdout", "--config", "skip_children=true"],
                         input=text, capture_output=True, text=True, cwd=root, check=True)
    return run.stdout


for folder in ["tests/conformance", "fixtures/contract"]:
    pins = pinned(root / folder / "SOURCE")
    assert pins, f"no pins in {folder}/SOURCE"
    for name, want in pins.items():
        assert sha(root / folder / name) == want, f"frozen file changed: {folder}/{name}"
law = (root / "fixtures/contract/tests/canon.rs.txt").read_text()
assert formatted(law) == formatted((root / "tests/canon.rs").read_text()), "acceptance contract changed: tests/canon.rs"
# Each check fails on a planted input: a changed vector byte, and a changed verdict in the law.
plant = (root / "tests/conformance/group.json").read_bytes() + b" "
assert hashlib.sha256(plant).hexdigest() != pinned(root / "tests/conformance/SOURCE")["group.json"], "missed vector plant"
changed = law.replace("Decision::Permitted", "Decision::Refused", 1)
assert changed != law and formatted(changed) != formatted(law), "missed contract plant"
print("passed: vectors and the canon profile's acceptance law unchanged; both plants detected")
