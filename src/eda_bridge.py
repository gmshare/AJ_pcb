"""嘉立创EDA CLI 桥接层（骨架，待客户端安装后启用）。

职责：
  1. doctor：检查 lceda-pro 客户端与 endpoint 状态
  2. open：打开 .eprj3 工程，拿到 sessionId
  3. netlist：通过 invoke 调 sch_ManufactureData.getNetlistFile() 导出网表
  4. 把网表交给 netlist_sync 做引脚同步

注意：本文件当前为骨架，未实际调用 CLI（客户端尚未安装）。
CLI 文档权威来源：https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md
"""

import json
import shutil
import subprocess

CLI = "lceda-pro"  # 国内版命令名；海外版为 easyeda-pro


def find_cli() -> str:
    """定位 lceda-pro，找不到返回空串。"""
    return shutil.which(CLI) or ""


def doctor() -> dict:
    """探测 CLI 端点状态。"""
    cli = find_cli()
    if not cli:
        return {"ok": False, "error": "未找到 lceda-pro，请安装嘉立创EDA专业版 4.1.70+"}
    r = subprocess.run([cli, "doctor"], capture_output=True, text=True, timeout=30)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout, "stderr": r.stderr}


def open_project(path: str) -> dict:
    """打开 .eprj3 工程，返回 sessionId。"""
    cli = find_cli()
    r = subprocess.run([cli, "open", "--path", path], capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout, "stderr": r.stderr}


def export_netlist(session_id: str, target_path: str) -> dict:
    """导出网表到工程目录（JS 脚本通过 invoke 执行）。"""
    cli = find_cli()
    js = f'''
const dir = "{target_path}";
const f = await eda.sch_ManufactureData.getNetlistFile("AJ_NET", "Protel2");
const txt = await f.text();
await eda.sys_FileSystem.saveFileToFileSystem(
  dir + "AJ_NET.net", new Blob([txt], {{ type: "text/plain" }}), undefined
);
return {{ saved: true, size: f.size }};
'''
    r = subprocess.run([cli, "invoke", "--session", session_id, "--code", js],
                       capture_output=True, text=True, timeout=120)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout, "stderr": r.stderr}


def main():
    d = doctor()
    print(json.dumps(d, ensure_ascii=False, indent=2))
    if not d.get("ok"):
        print("\n提示：客户端安装并打开后，doctor 的 connected 应为 true。")


if __name__ == "__main__":
    main()
