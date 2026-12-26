#!/usr/bin/env python3
"""Let the XNU bootstrap link fail without aborting the build.

build-xnu-4k-baseline.sh runs `set -euo pipefail` and calls `make` for the
bootstrap pass. That pass links the kernel before any external archive
builder has run, so the link is *expected* to report undefined symbols for
the driver archives (_boot_log_checkpoint, _native_verified_block_volume_device,
_sheng_boot_watchdog_policy, ...).

On Xcode 26.6 the bootstrap link apparently still exits 0, so the script
continues into the archive builders and the real link succeeds. On Xcode 26.3
the same link exits 1 and `set -e` aborts the whole build before the archives
are produced.

Fix: wrap that make invocation in a subshell whose exit status is discarded
(`|| true` on the final continuation line), so the bootstrap link becomes
advisory — which is what the comment at line 841 already describes.

Usage: python3 patch-xnu-bootstrap-link.py [path-to-build-xnu-4k-baseline.sh]
"""

from __future__ import annotations

import sys
from pathlib import Path

MARKER = "UNIXNU_BOOTSTRAP_LINK_OK"
TARGET_PREFIX = "make -C .cache/xnu-work \"${XNU_BUILD_TARGET:-build}\""


def patch(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").split("\n")
    if any(MARKER in line for line in lines):
        print(f"already patched: {path}")
        return

    start = next(
        (i for i, line in enumerate(lines) if line.startswith(TARGET_PREFIX)),
        None,
    )
    if start is None:
        raise SystemExit(f"make invocation not found in {path}")

    end = start
    while end + 1 < len(lines) and lines[end].rstrip().endswith("\\"):
        end += 1

    last = lines[end].rstrip()
    if last.endswith("\\"):
        raise SystemExit("unexpected: final continuation line still ends with \\")
    lines[end] = f"{last} || true  # {MARKER}: bootstrap link is advisory"

    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"patched lines {start + 1}..{end + 1} in {path}")
    print(f"{end + 1}: {lines[end]}")


def main() -> int:
    target = Path(
        sys.argv[1] if len(sys.argv) > 1 else "scripts/build-xnu-4k-baseline.sh"
    )
    if not target.is_file():
        raise SystemExit(f"not a file: {target}")
    patch(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
