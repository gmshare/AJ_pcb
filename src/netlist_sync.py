"""网表 → 固件引脚自动同步。

输入：lceda-pro 导出的 Protel2 网表 + 固件 config.h
输出：需要修改的引脚清单 + 可直接套用的新 config.h 片段

注意：本模块只解析网表文本，不依赖 EDA 客户端；
客户端装好后由 eda_bridge.py 负责调用 lceda-pro 导出网表给本模块。
"""

import re
from pathlib import Path

# Protel2 网表中网络名形如 I2S_LRC / I2S_BCLK / I2S_DIN，
# 通过 # 注释或网络标签关联到 ESP32-S3 的 GPIO。
NET_PIN = re.compile(r"(I2S_(?:LRC|BCLK|DIN))\s*[:=]?\s*GPIO(\d+)", re.I)
PIN_MACRO = re.compile(r"(#define\s+PIN_I2S_(LRC|BCLK|DIN)\s+)(\d+)")


def parse_netlist(text: str) -> dict:
    """从网表文本提取 I2S 网络 → GPIO 映射。"""
    out = {}
    for m in NET_PIN.finditer(text):
        out[m.group(1).upper()] = int(m.group(2))
    return out


def diff_config(config_text: str, net_map: dict) -> list:
    """返回需要修改的宏：(宏名, 旧值, 新值)。"""
    changes = []
    for m in PIN_MACRO.finditer(config_text):
        name = m.group(2).upper()
        old = int(m.group(3))
        new = net_map.get("I2S_" + name)
        if new is not None and new != old:
            changes.append((name, old, new))
    return changes


def make_patch(config_text: str, changes: list) -> str:
    """生成可直接套用的新 config.h 文本。"""
    def repl(m):
        name = m.group(2).upper()
        for n, _old, new in changes:
            if n == name:
                return f"{m.group(1)}{new}"
        return m.group(0)
    return PIN_MACRO.sub(repl, config_text)


def sync(config_path: str, netlist_path: str) -> tuple:
    cfg = Path(config_path).read_text()
    net = parse_netlist(Path(netlist_path).read_text())
    changes = diff_config(cfg, net)
    return changes, make_patch(cfg, changes)
