#!/usr/bin/env python3
"""测试网表自动同步：应识别出 LRC/DIN 两处错位并生成正确补丁。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from netlist_sync import sync

changes, patched = sync(str(ROOT / "case3_pin_mismatch/config.h"),
                        str(ROOT / "case3_pin_mismatch/netlist.net"))

print("=== 检测到的改动 ===")
for name, old, new in changes:
    print(f"PIN_I2S_{name}: {old} -> {new}")

print("\n=== 补丁后的 config.h ===")
print(patched)

assert len(changes) == 2, changes
assert ("LRC", 6, 4) in changes
assert ("DIN", 4, 6) in changes
assert "#define PIN_I2S_LRC    4" in patched
assert "#define PIN_I2S_DIN    6" in patched
print("\nPASS")
