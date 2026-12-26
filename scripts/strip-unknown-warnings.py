#!/usr/bin/env python3
"""Strip warning flags that Xcode 26.3's clang does not know.

Xcode 26.6 accepts these -Wno-* options; Xcode 26.3 rejects them with
-Werror,-Wunknown-warning-option, which fails every component build and
leaves the kernel link short of the driver symbols.

Fix: drop the offending options from every script that passes them.
Guarded by UNIXNU_STRIP_UNKNOWN_WARNINGS so it only runs when needed.

Usage: python3 strip-unknown-warnings.py <dir-or-file>...
"""

from __future__ import annotations

import sys
from pathlib import Path

# Options Xcode 26.3 clang does not recognize.
UNKNOWN = (
    "-Wno-unnecessary-virtual-specifier",
    "-Wno-ms-bitfield-padding",
)

MARKER = "UNIXNU_STRIP_UNKNOWN_WARNINGS"
SUFFIXES = {".py", ".sh"}


def strip_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        return False
    if not any(opt in text for opt in UNKNOWN):
        return False

    out: list[str] = []
    for line in text.split("\n"):
        if any(opt in line for opt in UNKNOWN) and MARKER not in line:
            indent = line[: len(line) - len(line.lstrip())]
            out.append(f"{indent}# {MARKER}: Xcode 26.3 clang rejects these -Wno-* options")
            stripped = line
            for opt in UNKNOWN:
                # Remove "'<opt>', " / '"<opt>", ' / "<opt> " forms used in
                # Python lists and shell strings.
                stripped = stripped.replace(f"'{opt}', ", "")
                stripped = stripped.replace(f"'{opt}',", "")
                stripped = stripped.replace(f", '{opt}'", "")
                stripped = stripped.replace(f'"{opt} ', "")
                stripped = stripped.replace(f" {opt}", "")
                stripped = stripped.replace(opt, "")
            out.append(stripped)
        else:
            out.append(line)

    path.write_text("\n".join(out), encoding="utf-8")
    print(f"stripped: {path}")
    return True


def main() -> int:
    targets = [Path(a) for a in sys.argv[1:]] or [Path("scripts")]
    changed = 0
    for target in targets:
        files = [target] if target.is_file() else sorted(target.rglob("*"))
        for path in files:
            if path.is_file() and path.suffix in SUFFIXES:
                changed += 1 if strip_file(path) else 0
    print(f"files changed: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
