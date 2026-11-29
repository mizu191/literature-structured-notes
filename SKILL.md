---
name: literature-structured-notes
description: 将一篇真实科研论文转换为“与原文章节对齐、字段完备、每条关键结论可回源定位、可复用可检索”的结构化笔记。用于文献总结、结构化笔记、论文精读、论文卡片、章节摘要、知识/术语提取、证据溯源、文献问答与核对等任务。当任务要求“阅读一篇论文并产出可核查、可回源、可继续加工的结构化笔记”时使用；不适用于只需泛读概括的快速摘要、不要求证据定位的纯翻译、或对非论文材料的闲聊式介绍。
---

# 文献总结与结构化笔记

把一篇真实论文变成**可核查、可回源、可复用**的结构化笔记，而不是压缩后的通读摘要。四项验收标准缺一不可：

1. **对得上** —— 笔记骨架与论文自己的章节和论证顺序一致，禁止套用“背景-方法-结果-结论”通用模板。
2. **留得住** —— 研究问题、数据、方法条件、主要发现、结论、局限，以及**让结论成立的前提条件**都被记录。
3. **找得回** —— 每条关键笔记指向原文具体位置（页/章节/段落/图表/公式）+ 逐字短引文，而不是笼统说“见原文”。
4. **用得上** —— 字段化、可检索、可并排比较，能被下一次阅读或写作直接复用。

## 输出格式（照此写 `/app/output/result.json`）

```json
{
  "case_id": "与 /input/case.json 一致",
  "status": "success | partial | failed | stuck",
  "status_reason": "非 success 时必填",
  "result": {
    "paper_card": {
      "research_question": "论文要回答的问题",
      "background_gap": "背景与待填补缺口",
      "data": { "dataset": "", "size": "", "composition": "", "split": "" },
      "methods": { "approach": "", "conditions": "", "baselines": "", "evaluation": "" },
      "key_findings": ["逐条主要发现"],
      "conclusions": "作者结论",
      "limitations": "局限",
      "premises_for_conclusions": ["让结论成立的前提/假设/条件，必填"],
      "key_figures_tables": [{ "id": "Fig. 2", "shows": "", "takeaway": "" }],
      "key_concepts_terms": [{ "term": "", "definition": "", "synonyms": [] }]
    },
    "chapter_notes": [
      {
        "section_id": "原文章节编号", "title": "原标题", "page_range": "起止页",
        "purpose": "", "methods": "", "results": [""],
        "conclusion": "", "next_link": "如何引出下一章",
        "key_evidence": [
          { "claim": "", "anchor": { "page": 5, "section": "3 Results", "figure": "Table 1", "quote": "原文逐字短引文" } }
        ]
      }
    ],
    "task_answer": { "任务直接要求的答案或翻译或提取结果" }
  },
  "evidence": [
    { "claim": "关键结论", "kind": "reported | inferred", "anchor": { "page": 5, "section": "", "paragraph": 2, "figure": "", "table": "", "equation": "", "quote": "≤80字原文" } }
  ],
  "uncertainty": { "not_reported": [], "uncertain": [], "inferred": [], "conflicts": [] },
  "sources": { "case_json": "/input/case.json", "task_md": "/input/task.md", "paper": "论文真实路径" },
  "change_record": [{ "step": "", "decision": "", "reason": "" }]
}
```

`output_contract` 声明的字段必须全部覆盖（字段存在即可；确无内容时保留空结构并说明，禁止为“非空”编造）。上述 `result` 只随任务类型变化：翻译改为 `translation`，问答改为 `questions`，提取改为 `items`，知识结构化改为 `concepts`+`relations`；其余任务不要被无关字段拖累。

## 执行步骤

1. 读 `/input/case.json` 和 `task.md`：确定 `case_id`、论文真实路径、`output_contract` 字段、任务类型。
2. 读论文全文，按**原文章节顺序**列出骨架，逐章标注目的/方法/结果/结论/承接。
3. 逐章精读，填 `chapter_notes`；再汇总成 `paper_card`（逐章用下面的六问，卡片用九字段）。
4. 每条关键结论附 `evidence`：页 + 章节 + 段落/图表/公式 + 逐字短引文。
5. 标注边界：`reported`（原文明说）/`inferred`（原文隐含，须写推断依据）/`not_reported`（未报告）/`uncertain`（矛盾或不清）。未报告 ≠ 不存在；不确定不得写成事实。
6. 写 `result.json`，覆盖 `output_contract` 全部字段；按实际完成度写 `status`。
7. 自检：对照 `references/quality-checklist.md` 逐项核对后定稿。

**铁律：实际文件是唯一事实依据。** 先读真实路径与任务要求，不根据领域标签、文件名或编号臆造论文内容；缺软件/缺数据如实报告，不得虚构。预算不足时优先保住主任务结果，任何时候中断都留下诚实的部分结果。

## 逐章抽取六问（直接套用）

1. 目的：本章要解决什么？承接上一章什么结论？
2. 方法/条件：用什么方法？关键参数、样本、设置是什么？（数值带单位）
3. 结果：得到哪些结果？数值是多少？由哪个图表/公式支撑？
4. 结论：作者由此得出什么结论？
5. 证据：每条结果对应页/章节/段落/图表/公式 + 逐字短引文。
6. 承接：本章结论如何引出下一章？

## 可选工具（不阻塞主任务）

- `scripts/prepare_paper.py`：生成带页码的页级源文本，便于精确锚点；失败则改用平台 `pdf-text-tool`。
- `scripts/validate_result.py`：校验封套、契约字段、页码与逐字短引文；工具不可用时人工核对，并记录 `verification_status=not_run`。
- 完整字段字典、锚点规则、异常处理、任务类型契约见 `references/`。这些是补充说明，产出笔记优先于读完它们。

## 异常要点

扫描件→OCR并标注误差；加密/权限受限→`failed` 并说明；双栏错序→先确认阅读顺序；图表公式缺失→`not_reported` 并用渲染工具看图，不猜数值；超长文→按章节分块；非中文论文→保留原文短引文作锚点。

## 最小示例

见 `assets/example/example.md`（合成示意，不代表任何正式案例结果）。
