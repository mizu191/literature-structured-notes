# literature-structured-notes（文献总结与结构化笔记）

把一篇真实科研论文转换为**与原文章节对齐、字段完备、逐条可回源、可复用可检索**的结构化笔记。这不是"压缩摘要"，而是"精读 + 结构化 + 证据回链"。

## 适用场景

- 文献总结、结构化笔记、论文精读
- 论文卡片（跨论文可比字段）
- 章节摘要、知识/术语提取
- 证据溯源、文献问答与核对
- 翻译（保留原文锚点）

**不适用**：只需泛读概括的快速摘要、不要求证据定位的纯翻译、非论文材料的闲聊式介绍。

## 目录结构

```
SKILL.md                         # 技能主体：目标、工作流、任务分派、可复用抽取提示、输出契约、异常处理入口
references/output-schema.md      # result.json 封套 + 论文卡片字段字典
references/task-types.md         # 总结/翻译/问答/提取/核对/知识结构化 六类结果契约
references/anchoring-rules.md    # 证据锚点规则（页/章节/段落/图表/公式/短引文）
references/exception-handling.md # 扫描件/加密/双栏/图表缺失/超长/非中文等异常
references/quality-checklist.md  # 对得上/留得住/找得回/用得上 四项自检
references/verification.md       # 可重复的页级源文本与锚点核验流程
templates/notes.md               # 可编辑 Markdown 笔记模板
templates/result-envelope.json   # result.json 可复制骨架
scripts/prepare_paper.py         # PDF 分页/分块提取与标题候选（标准库 + pdftotext）
scripts/validate_result.py       # 封套、契约字段、页码/块号/引文核验（仅标准库）
assets/example/example.md        # 最小调用示例 + 基线对照（合成示意）
README.md                        # 本说明
```

## 使用方法（调用步骤）

1. 准备输入：`/input/case.json`（含 `case_id`、论文路径、`output_contract`）、`/input/task.md`、论文 PDF。
2. Agent 加载本 Skill（`/skills/weekly-skill/SKILL.md`）。SKILL.md 中的 `references/`、`templates/`、`scripts/`、`assets/` 相对路径均相对于本技能根目录（`/skills/weekly-skill/`）解析。
3. Agent 按 SKILL.md 工作流执行：读输入后**立即写入部分结果**，随后增量完成主任务、章节覆盖、锚点回链与自检；工具失败不阻塞主任务，预算不足时保留诚实的 `partial`。
4. 输出：`/app/output/result.json`（机器可读结果）+ `/app/output/verification.json`（工具可用时的核验报告）+ 按需生成 `/app/output/notes.md`。

## 输入输出契约

- 输入：`/input/case.json`、`/input/task.md`、论文 PDF（真实路径以输入文件为准）。
- 输出：`/app/output/result.json`，封套字段 `case_id`、`status`、`result`、`evidence`、`uncertainty`、`sources`、`change_record`，外加 `output_contract` 声明的全部字段。字段语义见 `references/output-schema.md`。

## 关键方法

- **章节对齐**：按论文自己的章节建骨架（目的/方法/结果/结论/承接），禁止通用模板。
- **统一卡片**：研究问题/数据/方法/发现/结论/局限/结论前提/图表/术语 九类字段，供总结与跨论文比较；聚焦问答、翻译等任务不强制无关卡片字段。
- **预算与增量保存**：先落盘 `partial`，按“主任务 > 契约字段 > 锚点 > 扩展卡片 > 预览”分配预算，中断也有可用结果。
- **证据回链与充分性**：每条结论给"PDF 页序 + 章节 + 块号/图表/公式 + 短引文"锚点；关键结论另附连续 `evidence_text` 和 `support`，防止只摘数字而漏掉对象与条件。
- **显式覆盖清单**：`coverage.sections` 与 `coverage.questions` 记录每个章节/问题的完成状态及遗漏原因。
- **诚实边界**：区分 reported / inferred / not_reported / uncertain / conflicts。
- **机器核验**：`prepare_paper.py` 生成页级源文本；`validate_result.py --pages ... --case ... --report verification.json` 验证每条引文、页码与契约字段。

## 依赖与条件

- 运行环境需提供 PDF 文本/渲染工具（`pdf-text-tool`、`pdf-render-tool`、`ocr-tool` 等，由平台提供）；自动提取脚本调用 `pdftotext`。
- 两个 Python 脚本仅用标准库；Python 不可用时用 `references/quality-checklist.md` 人工核对，但不得声称已通过机器锚点核验。
- 无第三方依赖、无需联网、无凭据要求。

## 失败处理与自检

- 失败/部分完成必须写 `status` 与 `status_reason`，说明缺什么、为什么、可人工接管位置。
- 异常处置清单见 `references/exception-handling.md`。
- 收尾前逐项核对 `references/quality-checklist.md`。
