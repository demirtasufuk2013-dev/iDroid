#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare CPU instructions in two dyld shared caches.
Put next to iDroid's fw/isa_census.py.  usage: saios_census.py BASE_DIR NEW_DIR"""
import sys
from pathlib import Path
import numpy as np
from isa_census import CLASSES, mappings

# Newer than what an Exynos 2100 runs; isa_census.py does not count these.
EXTRA = {
    "MOPS memcpy/memset": (0xFB200C00, 0x19000400),
    "CSSC max/min imm":   (0x7FF00000, 0x11C00000),
    "CSSC max/min reg":   (0x7FE0F000, 0x1AC06000),
    "CSSC abs":           (0x7FFFFC00, 0x5AC02000),
    "CSSC cnt":           (0x7FFFFC00, 0x5AC01C00),
    "CSSC ctz":           (0x7FFFFC00, 0x5AC01800),
    "bc.cond (HBC)":      (0xFF000010, 0x54000010),
    "smstart/smstop":     (0xFFFFF8FF, 0xD503407F),
}
PATTERNS = {**{k: v[:2] for k, v in CLASSES.items()}, **EXTRA}


def census(root):
    files = [p for p in Path(root).rglob("dyld_shared_cache_arm64e*")
             if p.is_file() and p.suffix not in (".atlas", ".symbols", ".map")]
    if not files:
        sys.exit(f"error: no arm64e shared cache under {root}")
    totals, scanned = dict.fromkeys(PATTERNS, 0), 0
    for p in files:
        for _, size, off, _, prot in mappings(p):
            if not prot & 4:
                continue
            words = np.fromfile(p, dtype="<u4", count=size // 4, offset=off)
            if words.size != size // 4:
                sys.exit(f"error: truncated file {p}")
            scanned += words.size
            for name, (mask, val) in PATTERNS.items():
                totals[name] += int(np.count_nonzero((words & mask) == val))
    if not scanned:
        sys.exit(f"error: no executable mappings under {root}")
    return totals, scanned


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    (a, na), (b, nb) = census(sys.argv[1]), census(sys.argv[2])
    print(f"{'per million words':24}{'base':>12}{'new':>12}")
    for name in PATTERNS:
        print(f"{name:24}{a[name] * 1e6 / na:12.2f}{b[name] * 1e6 / nb:12.2f}")
    print(f"{'words scanned':24}{na:12,}{nb:12,}")
