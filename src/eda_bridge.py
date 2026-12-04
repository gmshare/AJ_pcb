"""嘉立创EDA CLI 桥接层。

职责：
  1. doctor / open：探测端点、打开 .eprj3 工程
  2. netlist：通过 invoke 调 sch_ManufactureData.getNetlistFile() 导出网表
  3. drc / bom：运行 DRC、导出 BOM
  4. 把网表交给 netlist_sync 做引脚同步

命令依据：https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md
注意：所有命令返回 JSON envelope {ok, value, logs, durationMs}；
      ok:true 只代表代码执行了，业务成功要看 value，必要时查磁盘产物。
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CLI = "lceda-pro"  # 国内版；海外版 easyeda-pro

# 用户目录安装（无需 sudo）：/home/aeolos/bin/lceda-pro -> /opt/apps 风格的本地副本
_USER_BIN = str(Path.home() / "bin")


def find_cli() -> str:
    """定位 CLI：先找 PATH，再找 ~/bin（免 sudo 安装位置）。"""
    found = shutil.which(CLI)
    if found:
        return found
    local = str(Path(_USER_BIN) / CLI)
    return local if Path(local).exists() else ""


def _ensure_path():
    """把 ~/bin 加入 PATH，确保 CLI 子进程能找到依赖。"""
    if _USER_BIN not in os.environ.get("PATH", ""):
        os.environ["PATH"] = _USER_BIN + os.pathsep + os.environ.get("PATH", "")


def _run(args: list, timeout: int = 120) -> dict:
    _ensure_path()
    cli = find_cli()
    if not cli:
        return {"ok": False, "error": f"未找到 {CLI}，请安装嘉立创EDA专业版 4.1.70+（CLI 内置于桌面客户端）"}
    try:
        r = subprocess.run([cli] + args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"命令超时：{args[0]}", "timeout": timeout}
    try:
        data = json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout, "stderr": r.stderr, "code": r.returncode}
    return data


def doctor() -> dict:
    """探测 endpoint 状态；connected 应为 true。"""
    return _run(["doctor"], timeout=30)


def open_project(path: str, headless: bool = False) -> dict:
    """打开 .eprj3 工程，返回 sessionId（在 value.sessionId）。"""
    args = ["open", "--path", path.replace("\\", "/")]
    if headless:
        args += ["--headless", "true"]
    return _run(args, timeout=60)


def invoke(session_id: str, js: str = None, code_file: str = None,
           args_json: str = None, timeout: int = 120) -> dict:
    """在会话内执行 JS；大脚本用 code_file 避免命令行长度限制。"""
    a = ["invoke", "--session", session_id]
    if code_file:
        a += ["--code-file", code_file]
    elif js:
        a += ["--code", js]
    else:
        return {"ok": False, "error": "invoke 需要 js 或 code_file"}
    if args_json:
        a += ["--args", args_json]
    return _run(a, timeout=timeout)


# JS 片段：导出网表到工程目录（路径用正斜杠）
_JS_NETLIST = r'''
const dir = __CLI__.args.dir;
await eda.sch_Document.save();
await eda.sch_Document.waitForAllDocsConsistent();
const f = await eda.sch_ManufactureData.getNetlistFile("AJ_NET", "Protel2");
const txt = await f.text();
const saved = await eda.sys_FileSystem.saveFileToFileSystem(
  dir + "AJ_NET.net", new Blob([txt], { type: "text/plain" }), undefined
);
return { saved: saved, size: f.size, name: f.name };
'''


def export_netlist(session_id: str, project_dir: str) -> dict:
    """导出原理图网表到工程目录，返回保存结果。"""
    result = invoke(session_id, js=_JS_NETLIST,
                    args_json=json.dumps({"dir": project_dir.replace("\\", "/")}))
    if result.get("ok") and not result.get("value", {}).get("saved", True):
        result["ok"] = False
        result["error"] = "saveFileToFileSystem 返回 false（同名文件可能因不覆盖而失败）"
    return result


_JS_DRC = r'''
await eda.sch_Document.save();
await eda.sch_Document.waitForAllDocsConsistent();
const verbose = await eda.sch_Drc.check(true, false, true);
const passed = await eda.sch_Drc.check(true, false, false);
return { passed: passed, violations: verbose };
'''


def check_drc(session_id: str) -> dict:
    """运行原理图 DRC，返回是否通过及违规列表。"""
    return invoke(session_id, js=_JS_DRC)


_JS_BOM = r'''
const dir = __CLI__.args.dir;
const bom = await eda.sch_ManufactureData.getBomFile("BOM", "xlsx");
const saved = await eda.sys_FileSystem.saveFileToFileSystem(dir + "BOM.xlsx", bom, undefined);
return { saved: saved, size: bom.size };
'''


def export_bom(session_id: str, project_dir: str) -> dict:
    """导出 BOM(xlsx) 到工程目录。"""
    return invoke(session_id, js=_JS_BOM,
                  args_json=json.dumps({"dir": project_dir.replace("\\", "/")}))


def close_session(session_id: str, destroy: bool = True) -> dict:
    """关闭会话；destroy=True 同时关窗口（仅用于 CLI 自己开的会话）。"""
    a = ["session", "close", "--session", session_id]
    if destroy:
        a += ["--destroy"]
    return _run(a, timeout=30)


def main():
    d = doctor()
    print("=== doctor ===")
    print(json.dumps(d, ensure_ascii=False, indent=2))
    if not d.get("ok") or not d.get("value", {}).get("connected"):
        print("\n提示：请先安装并打开嘉立创EDA专业版客户端，再运行本工具。")
        sys.exit(1)


if __name__ == "__main__":
    main()
