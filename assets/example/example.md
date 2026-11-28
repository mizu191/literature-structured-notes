# 最小调用示例

> **本文件全部为合成示意（synthetic illustration）**，用于说明接口与使用流程。它不代表任何正式案例结果，也不是对真实论文的笔记。

## 1. 输入示例

`/input/case.json`：

```json
{
  "case_id": "reading-10-demo-000",
  "paper": "/input/paper/demo-paper.pdf",
  "task_type": "literature_summary",
  "output_contract": {
    "fields": ["paper_card", "chapter_notes", "task_answer"]
  },
  "constraints": {
    "language": "zh",
    "anchor_granularity": "page+section+quote"
  }
}
```

`/input/task.md`：

```markdown
阅读 /input/paper/demo-paper.pdf，产出结构化笔记：
1) 与原文章节对齐的章节笔记；
2) 统一字段的论文卡片；
3) 逐条关键结论回源定位；
4) 标注未报告与不确定项。
```

`/input/paper/demo-paper.pdf`：一份合成示例论文（假设标题为 "A Synthetic Study of X"，含 §1 Introduction、§2 Methods、§3 Results、§4 Conclusion、Table 1、Fig. 2）。

## 2. 调用方式

Agent 加载本 Skill 后，收到上述输入即触发。执行要点：先读 `case.json`/`task.md` 确认真实路径与 `output_contract`，再建立页级源文本并读 PDF，按工作流产出 `/app/output/result.json` 与 `/app/output/notes.md`。可复现的命令骨架为：

```bash
python /skills/weekly-skill/scripts/prepare_paper.py /input/paper/demo-paper.pdf --out-dir /app/work
python /skills/weekly-skill/scripts/validate_result.py /app/output/result.json \
  --pages /app/work/paper-pages.json --case /input/case.json \
  --report /app/output/verification.json --warn
```

第二条命令会实际验证页码与短引文；示例中的 `demo-paper.pdf` 不存在，以上仅演示接口，不是已执行结果。

## 3. 示意输出

`/app/output/result.json`（节选）：

```json
{
  "case_id": "reading-10-demo-000",
  "status": "success",
  "status_reason": "",
  "result": {
    "paper_card": {
      "title": "A Synthetic Study of X",
      "authors": "A. Author, B. Author",
      "venue_year_doi": "示例期刊 · 2026 · (示例 DOI)",
      "research_question": "X 对 Y 是否有正向影响？",
      "background_gap": "已有研究未控制变量 Z",
      "data": { "dataset": "合成数据集 D", "size": "n=1000", "composition": "两组各 500", "split": "训练 70%/测试 30%" },
      "methods": { "approach": "随机对照", "conditions": "温度 25°C，时间 1h", "baselines": "基线 B", "evaluation": "准确率" },
      "key_findings": ["X 组的准确率比基线 B 高 4.2 个百分点"],
      "conclusions": "X 在控制 Z 后仍显著优于 B",
      "limitations": "仅合成数据，未做真实数据验证",
      "premises_for_conclusions": ["结论成立前提：分组随机、Z 已正确控制"],
      "key_figures_tables": [ { "id": "Fig. 2", "shows": "两组准确率对比", "takeaway": "X 组全面占优" } ],
      "key_concepts_terms": [ { "term": "X", "definition": "待测处理", "synonyms": ["treatment"] } ]
    },
    "chapter_notes": [
      { "section_id": "3", "title": "Results", "page_range": "4-6", "purpose": "报告主实验", "methods": "同 §2", "results": ["X 组准确率 91.2%"], "conclusion": "X 优于 B", "next_link": "为 §4 的结论提供直接证据", "key_evidence": [ { "claim": "X 组准确率 91.2%", "support": "Table 1 的 X 行与 accuracy 列对应", "evidence_text": "X reaches 91.2% accuracy under the controlled setting.", "anchor": { "page": 5, "section": "3 Results", "paragraph": 2, "table": "Table 1", "quote": "X reaches 91.2% accuracy" } } ] }
    ],
    "task_answer": { "summary": "（示意）X 在控制 Z 后显著优于基线 B。" },
    "coverage": {
      "sections": [
        {"section_id": "1", "title": "Introduction", "status": "covered"},
        {"section_id": "2", "title": "Methods", "status": "covered"},
        {"section_id": "3", "title": "Results", "status": "covered"},
        {"section_id": "4", "title": "Conclusion", "status": "covered"}
      ],
      "questions": []
    }
  },
  "evidence": [
    { "claim": "X 组准确率 91.2%", "kind": "reported", "support": "Table 1 的 X 行与 accuracy 列对应该值", "evidence_text": "Table 1 shows that X reaches 91.2% accuracy under the controlled setting.", "anchor": { "page": 5, "section": "3 Results", "table": "Table 1", "quote": "X reaches 91.2% accuracy" } }
  ],
  "uncertainty": { "not_reported": ["原文未报告置信区间"], "uncertain": [], "inferred": [], "conflicts": [] },
  "sources": { "case_json": "/input/case.json", "task_md": "/input/task.md", "paper": "/input/paper/demo-paper.pdf" },
  "change_record": [ { "step": "解析 PDF", "decision": "用 pdf-text-tool 提取正文", "reason": "样例为单栏文本 PDF" } ]
}
```

`/app/output/notes.md`：按 `templates/notes.md` 渲染的 Markdown 笔记（含锚点与边界）。

## 4. 说明

- 真实运行时 `result.json` 必须覆盖 `case.json` 里 `output_contract` 声明的全部字段。
- 上面数值均为示意，不取自任何真实论文。

## 5. 基线 Agent vs 本 Skill 的对照（示意）

同一输入下，**不加载 Skill 的基础 Agent** 通常产出：

```text
本文研究了 X 对 Y 的影响，提出了方法，实验表明 X 优于基线 B。
```

这段摘要的缺陷：丢失原文章节结构、没有数值与条件、没有页码/图表定位、没有局限与结论前提、无法核验。**加载本 Skill 后**的差异：

| 维度 | 基础 Agent（典型） | 本 Skill |
|---|---|---|
| 对得上 | 通用模板，脱离原文结构 | `chapter_notes` 逐章对齐，含 `next_link` 承接 |
| 留得住 | 缺数据/条件/局限/前提 | 九字段卡片 + `premises_for_conclusions` |
| 找得回 | "见原文" | 页 + 章节 + 段落 + 图表 + 逐字短引文 |
| 用得上 | 一段话，难检索 | `result.json` 字段化 + `notes.md` 可编辑 |

本对照为**方法层面的说明**，不是正式评测证据；正式增益以平台基础 Agent/Skill Agent 同输入对照为准。
