# EDA 接入进展（2026-12-04）

> 真实开发记录：安装客户端 → 验证 CLI → 跑官方练习 → 遇到卡点。

## 已完成

1. **安装客户端**：嘉立创EDA专业版 4.1.126（Linux x64），免 sudo 装到 `~/opt/lceda-pro`，软链 `~/.local/bin/lceda-pro`。官方 skill 检测器确认 `CLI usable: true`。
2. **CLI 全链路验证**：
   - `doctor` → `connected:true`、`versionMatch:true`
   - `open --headless` → 拿到 sessionId
   - `invoke` 执行 JS → 返回正确值
3. **官方 easyeda-cli-skill 安装**：置于 `~/.codebuddy/skills/easyeda-cli`，检测器通过。
4. **练习工程创建**（按教程流程）：
   - `createProject('练习555呼吸灯', 'practice555')` → UUID `9ffda6c...`
   - `openProject(uuid)` → ready
   - `createSchematic()` → `Schematic2`，页面 P1
   - `sch_SourcePrimitiveComponent.add(74HC04)` → 持久化成功

## 当前卡点

**网表导出返回空**：`getNetlistFile('AJ_PRACTICE_NET','Protel2')` 在只有单个未连线元件时返回 undefined。

原因分析：网表导出要求原理图满足校验（多引脚器件需正确连接、需有网络）。教程练习是完整的 555 呼吸灯电路，当前只放了 1 个元件，数据不足。

## 下一步

按教程把练习电路画完整（555 + 电阻 + 电容 + Type-C + 充电芯片 + 连线），再导出网表。验证通过后，用同样流程生成 AJ 板工程。

## 验证命令记录

```bash
export PATH="$HOME/.local/bin:$PATH"
lceda-pro doctor
lceda-pro open                      # 拿 sessionId
lceda-pro invoke --session <S> --code 'return 1+1'
lceda-pro doc api --class-name DMT_Project --method-name createProject
```
