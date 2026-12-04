#!/usr/bin/env python3
"""运行全部测试案例，输出结构化结果。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from diagnostics import check_pins, check_partition, diagnose_serial, format_report

cases = []

# case1: BOD
r = diagnose_serial((ROOT / "case1_brownout/serial.log").read_text())
cases.append(("case1 BOD", any(f.rule == "R3" and f.severity == "error" for f in r), format_report(r)))

# case2: SPIFFS 分区重叠
r2 = diagnose_serial((ROOT / "case2_spiffs/serial.log").read_text())
r2b = check_partition((ROOT / "case2_spiffs/partitions.csv").read_text(),
                      (ROOT / "case2_spiffs/extra_flags.txt").read_text())
ok2 = (any(f.rule == "R2" and f.severity == "error" for f in r2)
       and any(f.rule == "R2" and f.severity == "error" for f in r2b))
cases.append(("case2 SPIFFS 冲突", ok2, format_report(r2 + r2b)))

# case3: 引脚错位
r3 = check_pins((ROOT / "case3_pin_mismatch/config.h").read_text(),
                (ROOT / "case3_pin_mismatch/netlist.net").read_text())
ok3 = sum(1 for f in r3 if f.severity == "error") == 2  # LRC 与 DIN 错位
cases.append(("case3 引脚错位", ok3, format_report(r3)))

failed = 0
for name, ok, report in cases:
    print(f"\n===== {name} : {'PASS' if ok else 'FAIL'} =====")
    print(report)
    if not ok:
        failed += 1

print(f"\n总计 {len(cases)} 个案例，失败 {failed} 个")
sys.exit(1 if failed else 0)
