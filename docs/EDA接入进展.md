# EDA 接入进展（2026-12-04 ~ 12-05）

> 真实开发记录：安装客户端 → 验证 CLI → 跑官方练习 → 遇到卡点 → 定位根因 → 网表导出跑通。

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

## 昨日卡点（2026-12-04）

**现象**：`getNetlistFile('AJ_PRACTICE_NET','Protel2')` 返回 undefined。
昨日初步判断为"元件未连线、数据不足"，并要求把练习电路画完整。**该判断在 12-05 被证伪**，真正原因见下一节。

## 2026-12-05：LED 灯测试，网表导出跑通

### 根因

1. **网表/DRC 接口只对"已打开并激活的图页"有效**。昨天只 `open` 了工程（拿到 sessionId），没有调用 `DMT_EditorControl.openDocument()` 打开原理图页，所以画布尚未重建，`getNetlistFile` 一直返回 undefined。这是与元件数量、连线数量无关的前提条件。
2. **网表类型参数必须传枚举值**（如 `'JLCEDA'`），不能传成员名 `'JLCEDA_PRO'`；后者会抛 `SYS_ApiError / INVALID_PARAM`。

正确的前置流程：`openDocument(pageUuid)` → `waitForDocumentReady(tabId)` → `waitForAllDocsConsistent()` → `getNetlistFile(...)`。

### 测试内容

在昨天的 `练习555呼吸灯` 工程 `Schematic2/P1` 上，采用最小闭环路线（不画完整的 555 电路）：

- 放置 D1 = 发光二极管(红色)_LED(Red)，R1 = 电阻_Resistor（1kΩ）
- 连线三条：`LED_A`（D1.2↔R1.1）、`GND`（D1.1）、`VCC`（R1.2）
- 每条 Source 写入后 `waitForPersistReady`，读取前 `waitForAllDocsConsistent`

### 验证结果

- 网表导出成功：`LED测试网表.enet`，10785 字节
- 网表内容：组件 `U1`(74HC04，昨日元件)、`D1`、`R1`；网络归属 `GND:[D1.1]`、`LED_A:[D1.2, R1.1]`、`VCC:[R1.2]`，全部正确
- DRC：`SCH_Drc.check(true,false,true)` 返回 D1/R1 引脚均已归属网络；3 个 `MISSFOOTPRINT` fatalError 是测试电路未选封装所致（预期，不影响 CLI 闭环验证）；另有昨日 U1 的悬空引脚 warning
- 产物：`/home/aeolos/Documents/LCEDA-Pro/projects/练习555呼吸灯/LED测试网表.enet`
- 测试会话已 `session close --destroy` 关闭

结论：**EDA CLI 的"工程 → 原理图 → 元件 → 连线 → 网表导出"全链路已实质跑通**，赛事准入门槛中"实质接入 EDA 工程"具备可验证证据。

## 下一步

用同一流程生成 AJ 板工程，并补齐 DRC 清零（封装）、Gerber/BOM/坐标导出，完成 G1 验收。

## 验证命令记录

```bash
export PATH="$HOME/.local/bin:$PATH"
lceda-pro doctor
lceda-pro open                      # 拿 sessionId
lceda-pro invoke --session <S> --code 'return 1+1'
lceda-pro doc api --class-name DMT_Project --method-name createProject
```
