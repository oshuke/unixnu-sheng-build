#!/usr/bin/env python3
"""Append -D__ARM_ARCH_8_2__=1 to EXTRA_CFLAGS in build-xnu-4k-baseline.sh.

XNU's osfmk/kern/sched_clutch.c asserts that os_atomic_rmw_loop() uses the
CAS implementation:

    #if OS_ATOMIC_USE_LLSC
    #error "Expecting CAS implementation of os_atomic_rmw_loop()"
    #endif

OS_ATOMIC_USE_LLSC is 0 only when both __arm64__ and __ARM_ARCH_8_2__ are
defined (libkern/os/atomic_private.h). Xcode 26.3's clang defines __arm64__
but not __ARM_ARCH_8_2__, so the LL/SC branch is selected and the #error
fires. Declaring ARMv8.2 explicitly restores the CAS path.

Usage: python3 patch-xnu-armv82.py [path-to-build-xnu-4k-baseline.sh]
"""

from __future__ import annotations

import sys
from pathlib import Path

MARKER = "UNIXNU_FORCE_ARMV8_2"
BASE_PREFIX = "EXTRA_CFLAGS=${XNU_EXTRA_CFLAGS:-"
INSERT_LINES = (
    f"# {MARKER}: Xcode 26.3 clang omits __ARM_ARCH_8_2__",
    'EXTRA_CFLAGS="$EXTRA_CFLAGS -D__ARM_ARCH_8_2__=1"',
)


def patch(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        print(f"already patched: {path}")
        return False

    lines = text.split("\n")
    out: list[str] = []
    done = False
    for line in lines:
        out.append(line)
        if not done and line.startswith(BASE_PREFIX):
            out.extend(INSERT_LINES)
            done = True

    if not done:
        raise SystemExit(f"base line not found in {path}")

    path.write_text("\n".join(out), encoding="utf-8")
    print(f"patched: {path}")
    return True


def main() -> int:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "scripts/build-xnu-4k-baseline.sh")
    if not target.is_file():
        raise SystemExit(f"not a file: {target}")
    patch(target)
    for index, line in enumerate(target.read_text(encoding="utf-8").split("\n"), 1):
        if MARKER in line:
            print(f"{index}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
