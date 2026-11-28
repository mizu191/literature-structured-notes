---
name: literature-structured-notes
description: 将一篇真实科研论文转换为“与原文章节对齐、字段完备、每条关键结论可回源定位、可复用可检索”的结构化笔记。用于文献总结、结构化笔记、论文精读、论文卡片、章节摘要、知识/术语提取、证据溯源、文献问答与核对等任务。当任务要求“阅读一篇论文并产出可核查、可回源、可继续加工的结构化笔记”时使用；不适用于只需泛读概括的快速摘要、不要求证据定位的纯翻译、或对非论文材料的闲聊式介绍。
---

# 文献总结与结构化笔记

把一篇真实论文变成**可核查、可回源、可复用**的结构化笔记，而不是压缩后的通读摘要。本技能是一套工作流程与判定规则；它指导 Agent 逐章精读并产出带证据锚点的字段化结果。

## 目标：四项验收标准（缺一不可）

1. **对得上** —— 笔记骨架与论文自己的章节与论证顺序一致，禁止套用"背景-方法-结果-结论"通用摘要模板而丢掉原文结构。
2. **留得住** —— 研究问题、数据、方法条件、主要发现、结论、局限，以及**让结论成立的前提条件**都被记录。
3. **找得回** —— 每条关键笔记都能指向原文具体位置（章节/段落/页码/图表/公式），而不是笼统说"见原文"。
4. **用得上** —— 字段化、可检索、可并排比较，能被下一次阅读或写作直接复用。

## 输入契约

- `/input/case.json` —— 案例元数据：`case_id`、论文真实路径、任务说明、`output_contract` 字段、约束。
- `/input/task.md` —— 具体任务要求。
- 论文原文（PDF；真实路径通常写在 `case.json` 或 `task.md` 中）。

**铁律：实际文件是事实依据。** 第一步必须读取 `case.json` 与 `task.md` 中的真实路径、真实 `output_contract` 和真实任务要求；不得根据领域标签、文件名或 ARMI 编号臆造论文内容或字段。论文内容只以实际读取的 PDF 为准。

## 工作流（按序执行，每步产出可复核中间结果）

把中间产物放在 `/app/work/`，最终产物放在 `/app/output/`。

1. **读输入与边界** —— 读 `case.json`、`task.md`，确定：`case_id`、论文真实路径、`output_contract` 声明的字段、任务类型（总结 / 翻译 / 问答 / 提取 / 核对 / 知识结构化）与评分所需证据范围。
2. **先保存可交付的部分结果** —— 立即按 `templates/result-envelope.json` 创建 `/app/output/result.json`：写入真实 `case_id`、`sources`、空而明确的任务结构、`uncertainty`、`change_record`，暂标 `status=partial` 并说明“正在解析”。每完成一个问题或章节就更新一次，避免超时导致完全没有结果。
3. **建立可核验源文本** —— 工具可用时运行 `python /skills/weekly-skill/scripts/prepare_paper.py <论文真实路径> --out-dir /app/work`，生成带页码与稳定块号的 `paper-pages.json`、阅读顺序文本、版面文本和标题候选。若 Python/pdftotext 不可用，改用平台 `pdf-text-tool` 并保留 PDF 页序；扫描件按异常流程 OCR，不得猜写。工具失败不阻塞主任务，在 `change_record` 记录原因与降级方式。
4. **建章节与问题覆盖清单** —— 对照原文复核 `outline-candidates.json`（它只是启发式候选）；列出论文实际章节和任务问题，标记 `covered / not_present / not_extracted`。双栏论文须对照 `paper-layout.txt` 或渲染页确认阅读顺序。
5. **主任务优先** —— 按 `references/task-types.md` 先完成题目明确要求的结果：翻译逐段译、问答逐题答、提取逐项核对。只有“总结 / 结构化笔记”或 `output_contract` 明确要求时，才展开完整 `chapter_notes` 与九字段 `paper_card`；不得为无关卡片字段牺牲主任务。
6. **逐章/逐项抽取** —— 对所需章节或问题抽取目的、方法/条件、结果、结论与关键证据；数值带单位，限制条件和结论前提必须保留。
7. **锚点回链与证据充分性** —— 每条关键结论按 `references/anchoring-rules.md` 附上 PDF 页序 / 章节 / 块号 / 图表 / 公式 / 短引文；短引文只负责定位，还须给连续 `evidence_text`（足以支持结论的 1–3 句原文）与 `support`（比较对象、条件、数值如何对应结论）。区分 `reported`、`inferred`、`not_reported`、`uncertain`；未报告 ≠ 不存在，不确定不得写成事实。
8. **更新最终结果与状态** —— 覆盖全部 `output_contract` 字段（字段存在即可；确无内容时保留空结构并说明，禁止为“非空”编造），检查覆盖清单，依据实际完成度写 `success / partial / failed / stuck` 与原因。
9. **机器核验 + 自检** —— 已生成页级源文本时运行 `python /skills/weekly-skill/scripts/validate_result.py /app/output/result.json --pages /app/work/paper-pages.json --case /input/case.json --report /app/output/verification.json --warn`。任何真实锚点错误须修正或降级；若工具不可用，则记录 `verification_status=not_run`、原因和人工复核范围，不得伪称机器通过。详见 `references/verification.md` 与 `references/quality-checklist.md`。
10. **可编辑笔记（按任务与预算决定）** —— 需要时另存 `/app/output/notes.md`（模板见 `templates/notes.md`）。若任务要求 Office/slide/图表交付，必须同时给出真实渲染的 PDF/PNG 预览；预算不足时优先保住 `result.json` 与证据，不牺牲主任务。

**预算优先级**：主任务答案 > `output_contract` 字段 > 证据锚点 > 论文卡片扩展 > 排版预览。执行预算为 64 次请求、900 秒时，先完成覆盖再深化细节；任何时候中断都必须留下诚实的部分结果。

## 输出契约（要点）

详细字段与语义见 `references/output-schema.md`。每个案例的 `result.json` 至少包含：

| 字段 | 要求 |
|---|---|
| `case_id` | 与输入一致 |
| `status` | 若 `output_contract` 规定了枚举则以它为准；否则用 `success` / `partial` / `failed` / `stuck` 之一，非 success 时给出 `status_reason`。其中"无法判断 / 拒绝 / 阻塞"统一用 `status_reason` 具体说明 |
| `result` | 阅读/解析/翻译/问答/提取的结构化结果，覆盖任务要求 |
| `evidence` | 逐条关键结论的原文定位（页/章节/段落/图表/公式/短引文） |
| `uncertainty` | `not_reported`、`uncertain`、`inferred`、`conflicts` 列表 |
| `sources` | `case.json`、`task.md`、论文的真实路径 |
| `change_record` | 关键取舍与修改记录（诚实、可复核） |
| + `output_contract` 声明的全部字段 | 从 `case.json` 读出的真实字段，逐一覆盖 |

**诚实原则**：状态只能是实际做到的；部分完成必须写清缺了什么、为什么；无法判断要写明原因；缺软件/缺数据要如实报告，不得虚构。

## 任务类型与结果形状

读 `task.md` 确定任务类型后，`result` 按对应形状输出（详细契约见 `references/task-types.md`）：

| 任务类型 | `result` 主形状 | 完成标准 |
|---|---|---|
| 总结 / 结构化笔记 | `paper_card` + `chapter_notes` | 逐章对齐 + 论文级要素 + 结论前提，每条可回源 |
| 翻译 | `translation`：原文段与译文逐段并列 | 逐段回源，原文短引文作锚点 |
| 问答 | `questions`: `[{q, a, anchor}]` | 每个答案带锚点；答不上的标 `not_reported` |
| 提取 / 核对 | `items`: `[{item, value, anchor, status}]` | `status` 区分 `confirmed` / `not_found` / `conflicting` |
| 知识结构化 | `concepts` + `relations` | 每条概念/关系回源，术语归并无重复矛盾 |

**`paper_card` 按需展开**：总结/结构化笔记必须含完整卡片与 `chapter_notes`；其他任务只填 `output_contract` 或题目要求的论文级字段，不强制九字段全套。这样既不漏“留得住”的核心要素，也避免在翻译、问答等聚焦任务中浪费预算。

## 可复用抽取提示（逐章逐字段，直接套用）

对每个章节，依次回答以下问题，每条答案都落到带锚点的 `evidence`：

1. **目的**：这一章要解决什么问题？承接上一章的什么结论？
2. **方法/条件**：用了什么方法？关键参数、样本、设置是什么？（数值必须带单位）
3. **结果**：得到哪些结果？数值是多少？由哪个图表/公式支撑？
4. **结论**：作者由此得出什么结论？
5. **证据**：每条结果对应的页 / 章节 / 段落 / 图表 / 公式 + 逐字短引文（≤80 字）。
6. **承接**：本章结论如何引出下一章？

论文卡片九字段用同一套问题：`research_question`（论文要回答的问题）、`background_gap`（背景与待填补缺口）、`data`（数据集/来源/规模/构成/划分）、`methods`（方法/条件/参数/基线/指标）、`key_findings`（逐条主要发现）、`conclusions`（作者结论）、`limitations`（局限）、`premises_for_conclusions`（让结论成立的前提/假设/条件）、`key_figures_tables` 与 `key_concepts_terms`（关键图表与术语）。

**禁止**：用"本文研究了 X、提出 Y、实验表明 Z"的通用模板代替逐章抽取；禁止只给结论不给锚点。

## 异常处理

常见异常与处置见 `references/exception-handling.md`，要点：
- 扫描件 → 用 `ocr-tool`，标注 OCR 误差风险；
- 加密 / 权限受限 → `status=failed` 并说明原因；
- 双栏错序 → 用分栏解析并校验阅读顺序；
- 图表 / 公式缺失 → 标注 `not_reported`，用 `pdf-render-tool` 查看页面图；
- 超长文本 → 按章节分块，逐块小结再合并；
- 非中文论文 → 保留原文短引文作为锚点，译文与原文并列。

## 最小示例

完整"输入 → 调用 → 示意输出"见 `assets/example/example.md`。该示例为**合成示意**，不代表任何正式案例结果。

## 质量自检（收尾前必做）

逐项核对 `references/quality-checklist.md`。若任一项不满足，先修正再定稿；无法修正的，在 `result.json` 的 `change_record` 中如实说明。
