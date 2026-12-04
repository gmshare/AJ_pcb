#!/usr/bin/env python3
"""AJ-PCB 自检工具命令行入口。"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diagnostics import check_pins, check_partition, diagnose_serial, format_report


def main():
    ap = argparse.ArgumentParser(description="AI-PCB 软硬件协同自检工具 v0.1")
    sub = ap.add_subparsers(dest="cmd")

    p1 = sub.add_parser("diagnose", help="串口日志故障诊断")
    p1.add_argument("logfile")

    p2 = sub.add_parser("check-pins", help="引脚一致性检查")
    p2.add_argument("config")
    p2.add_argument("netlist")

    p3 = sub.add_parser("check-partition", help="分区重叠检查")
    p3.add_argument("partitions")
    p3.add_argument("extra_flags", nargs="?", default="")

    args = ap.parse_args()
    if args.cmd == "diagnose":
        findings = diagnose_serial(Path(args.logfile).read_text(encoding="utf-8", errors="replace"))
    elif args.cmd == "check-pins":
        findings = check_pins(Path(args.config).read_text(), Path(args.netlist).read_text())
    elif args.cmd == "check-partition":
        findings = check_partition(Path(args.partitions).read_text(), args.extra_flags)
    else:
        ap.print_help()
        return
    print(format_report(findings))


if __name__ == "__main__":
    main()
