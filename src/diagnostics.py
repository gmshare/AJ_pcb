"""软硬件协同自检引擎 —— 纯标准库实现，无第三方依赖。

规则来源：docs/自检规则清单.md（真实项目排障记录）。
"""

import re
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule: str
    severity: str          # error | warning | info
    evidence: str
    suggestion: str

    def to_dict(self):
        return asdict(self)


# ---- R1 引脚一致性 -------------------------------------------------------
PIN_MACRO = re.compile(r"#define\s+PIN_I2S_(LRC|BCLK|DIN)\s+(\d+)")
NET_PIN = re.compile(r"(I2S_(?:LRC|BCLK|DIN))\s*:\s*GPIO(\d+)", re.I)


def check_pins(config_text: str, netlist_text: str) -> list:
    """比对固件 config.h 宏与网表引脚映射。"""
    fw = {m.group(1).upper(): int(m.group(2)) for m in PIN_MACRO.finditer(config_text)}
    net = {}
    for m in NET_PIN.finditer(netlist_text):
        key = m.group(1).upper()
        net[key] = int(m.group(2))

    findings = []
    if not fw:
        return [Finding("R1", "warning", "未在 config.h 找到 PIN_I2S_* 宏", "确认固件是否使用该命名")]
    if not net:
        return [Finding("R1", "warning", "网表中未找到 I2S_* 引脚标注", "按 I2S_LRC:GPIOx 格式标注网表")]

    for name in ("LRC", "BCLK", "DIN"):
        f, n = fw.get(name), net.get("I2S_" + name)
        if f is None or n is None:
            continue
        if f != n:
            findings.append(Finding(
                "R1", "error",
                f"I2S_{name}: 固件 GPIO{f} ≠ 网表 GPIO{n}",
                f"同步 config.h 的 PIN_I2S_{name} 为 GPIO{n}，并同步布局文档后重新烧录",
            ))
    if not findings:
        findings.append(Finding("R1", "info", "引脚映射一致", ""))
    return findings


# ---- R2 分区重叠 ---------------------------------------------------------
PART_LINE = re.compile(r"^\s*([A-Za-z0-9_]+)\s*,\s*data\s*,\s*[^,]+,\s*(0x[0-9a-fA-F]+)\s*,\s*(0x[0-9a-fA-F]+)", re.I)
EXTRA_FLAG = re.compile(r"(0x[0-9a-fA-F]+)\s+\S+\.bin")


def _num(s: str) -> int:
    return int(s, 0)


def check_partition(partitions_text: str, extra_flags: str) -> list:
    """检测模型文件烧录地址是否落在其他数据分区内。"""
    regions = []
    for line in partitions_text.splitlines():
        m = PART_LINE.match(line)
        if m:
            name, off, size = m.group(1), _num(m.group(2)), _num(m.group(3))
            regions.append((name, off, off + size))

    findings = []
    for m in EXTRA_FLAG.finditer(extra_flags or ""):
        addr = _num(m.group(1))
        hits = [n for (n, lo, hi) in regions if lo <= addr < hi]
        if hits:
            findings.append(Finding(
                "R2", "error",
                f"模型文件烧录地址 {hex(addr)} 落在分区 {', '.join(hits)} 内",
                "改用不含模型烧录的分区方案（如 huge_app），或调整分区表避开该地址",
            ))
    if not findings:
        findings.append(Finding("R2", "info", "未发现分区重叠", ""))
    return findings


# ---- R3 欠压 BOD ---------------------------------------------------------
BOD = re.compile(r"Brownout detector was triggered|BOD:", re.I)
TRIGGER_HINT = re.compile(r"\[(?:SPEECH|DC|VOICE)\].*|播|speak|out", re.I)


def diagnose_serial(log_text: str) -> list:
    """从串口日志判定故障类型。"""
    findings = []
    lines = log_text.splitlines()

    if any(BOD.search(l) for l in lines):
        ctx = ""
        for i, l in enumerate(lines):
            if BOD.search(l):
                ctx = lines[i - 1] if i > 0 else ""
                break
        hint = "播报/大电流动作" if TRIGGER_HINT.search(ctx) else "某动作"
        findings.append(Finding(
            "R3", "error",
            f"检测到欠压复位（BOD），前序动作：{ctx.strip()[:60]}",
            "查电源电流（≥2A）、GND 共地、VIN/SD 接线；若为 USB 供电，换独立电源验证",
        ))

    if re.search(r"SPIFFS:\s*mount failed|-\s*10025", log_text, re.I):
        findings.append(Finding(
            "R2", "error",
            "SPIFFS 挂载失败（-10025）",
            "检查分区偏移是否变更、模型文件是否覆盖 SPIFFS 区；用 mkspiffs 离线灌空镜像，勿运行时格式化",
        ))

    if re.search(r"esp_core_dump_flash.*corrupted|Backtrace.*SPIFFSFS::format", log_text, re.I):
        findings.append(Finding(
            "R4", "error",
            "检测到运行时格式化触发的 panic",
            "改用离线镜像（mkspiffs + esptool），不要在 setup 里调用 SPIFFS.begin(true)",
        ))

    if not findings:
        findings.append(Finding("R0", "info", "未识别到已知故障模式", ""))
    return findings


def format_report(findings: list) -> str:
    out = ["# 自检报告", ""]
    for f in findings:
        icon = {"error": "[X]", "warning": "[!]", "info": "[OK]"}[f.severity]
        out.append(f"- {icon} **{f.rule}** {f.evidence}")
        if f.suggestion:
            out.append(f"    - 建议：{f.suggestion}")
    return "\n".join(out)
