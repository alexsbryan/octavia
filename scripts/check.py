#!/usr/bin/env python3
"""The reproducible gate; a missing tool or failed command is never skipped."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
commands = [
    ["cargo", "fmt", "--all", "--check"],
    [sys.executable, "scripts/check_frozen.py"],
    ["cargo", "clippy", "--locked", "--all-targets", "--", "-D", "warnings"],
    ["cargo", "test", "--locked"],
    [sys.executable, "scripts/check_plants.py"],
]
for command in commands:
    print("check:", " ".join(command), flush=True)
    subprocess.run(command, cwd=root, check=True)
print("passed: octavia gate", flush=True)
