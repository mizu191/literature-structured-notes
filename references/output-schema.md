# 输出契约与字段字典

本文件定义 `/app/output/result.json` 的封套结构与"论文卡片"的规范字段。执行时必须同时覆盖 `case.json` 里 `output_contract` 声明的字段——它们是评分所需的证据范围，不得遗漏。

## 1. result.json 封套（Envelope）

```json
{
  "case_id": "字符串，与输入一致",
  "status": "success | partial | failed | stuck（若 output_contract 规定其它枚举，以它为准）",
  "status_reason": "非 success 时必填；说明缺了什么、为何缺、可人工接管的位置；无法判断/拒绝/阻塞等情形在此具体说明",
  "result": { "见下文第 2、3、4 节" },
  "evidence": [
    {
      "claim": "被支撑的关键结论（简短）",
      "kind": "reported | inferred",
      "support": "该原文为何足以支持此结论；说明比较对象、条件和数值对应关系",
      "evidence_text": "连续原文证据片段，保留足以支持结论的上下文（通常为 1–3 句）",
      "anchor": {
        "page": "PDF 文件页序（从 1 开始；若印刷页码不同，在 change_record 说明映射）",
        "section": "章节标题/编号",
        "paragraph": "章节内第几段（可选）",
        "block_id": "prepare_paper.py 生成的稳定块号，如 p005-b02（可选，非出版方 ID）",
        "figure": "图表编号，如 Fig. 2",
        "table": "表编号，如 Table 1",
        "equation": "公式编号，如 Eq. 3",
        "quote": "与结论对应的原文短引文（≤80 字/词），便于复核"
      }
    }
  ],
  "uncertainty": {
    "not_reported": ["原文未报告、又无法从其它章节推出的项"],
    "uncertain": ["原文表述不清或自相矛盾、无法判断的项"],
    "inferred": ["由我根据原文隐含信息推断的项，须标注推断依据"],
    "conflicts": ["任务要求与论文实际内容之间的实质冲突"]
  },
  "sources": {
    "case_json": "/input/case.json",
    "task_md": "/input/task.md",
    "paper": "论文真实路径（从 case.json/task.md 读到的实际值）"
  },
  "change_record": [
    { "step": "做了哪步", "decision": "做了什么取舍", "reason": "为什么" }
  ]
}
```

封套是强制结构；`result` 内部按任务类型展开（见下）。`evidence` 可空但绝不省略——没有证据定位的"结论"要么补锚点，要么降级为 `uncertainty.inferred` 或 `not_reported`。

## 2. 论文卡片（paper_card，统一字段，可并排比较）

跨论文可比的字段集。每条 `value` 都要有对应的 `evidence` 条目（锚点）。

```json
{
  "title": "论文标题",
  "authors": "作者列表（首作者 + et al. 或全列表）",
  "venue_year_doi": "期刊/会议、年份、DOI/arXiv 号（原文有则填，没有则注明 not_reported）",
  "research_question": "论文要回答的研究问题",
  "background_gap": "研究背景与待填补的缺口",
  "data": {
    "dataset": "数据名称/来源",
    "size": "样本量/规模",
    "composition": "样本构成、分布、分组",
    "split": "训练/验证/测试划分（若适用）"
  },
  "methods": {
    "approach": "核心方法/模型/思路",
    "conditions": "关键实验条件与参数取值",
    "baselines": "对照/基线（若适用）",
    "evaluation": "评价指标与衡量方式"
  },
  "key_findings": ["主要发现（逐条，每条可回源）"],
  "conclusions": "作者结论",
  "limitations": "作者声明或可辨识的局限",
  "premises_for_conclusions": ["让结论成立的前提/假设/条件（最易被忽略，必须写）"],
  "key_figures_tables": [
    { "id": "Fig. 2", "shows": "它展示了什么", "takeaway": "与论证的关系" }
  ],
  "key_concepts_terms": [
    { "term": "术语/缩写", "definition": "论文中的含义", "synonyms": ["同义/等价表述"] }
  ]
}
```

## 3. 章节笔记（chapter_notes，与原文结构对齐）

按论文**自己的**章节顺序展开，不套通用模板。每章：

```json
{
  "section_id": "原文章节编号，如 2.1",
  "title": "原文章节标题",
  "page_range": "该章起始-结束页码",
  "purpose": "本章要解决什么",
  "methods": "本章用到的方法/条件",
  "results": "本章结果（逐条）",
  "conclusion": "本章结论",
  "next_link": "本章结论如何引出下一章（承接关系）",
  "key_evidence": [
    { "claim": "本章关键点", "support": "证据如何支撑该点", "evidence_text": "连续原文片段", "anchor": { "page": 4, "paragraph": 2, "quote": "..." } }
  ]
}
```

## 4. 覆盖清单（coverage，防止静默遗漏）

```json
{
  "coverage": {
    "sections": [
      { "section_id": "3", "title": "Results", "status": "covered | not_present | not_extracted", "reason": "未覆盖时必填" }
    ],
    "questions": [
      { "item": "任务问题或提取项", "status": "answered | not_reported | uncertain", "reason": "未回答或不确定时必填" }
    ]
  }
}
```

总结/结构化笔记应列出论文全部主要章节；问答、提取、核对任务应列出全部问题或提取项。`covered/answered` 不等于内容正确，仍须有证据；`not_extracted/not_reported/uncertain` 是诚实状态，不得省略条目伪装完成。

## 5. 任务答案（task_answer）

根据 `task.md` 的具体要求映射。常见形态：

- **问答**：`{"questions": [{"q": "...", "a": "...", "anchor": {...}}]}`
- **翻译**：`{"source": "原文段落", "translation": "译文", "anchor": {...}}`，译文与原文并列。
- **提取/核对**：`{"items": [{"item": "...", "value": "...", "anchor": {...}, "status": "confirmed|not_found|conflicting"}]}`
- **知识结构化**：`{"concepts": [...], "relations": [...], "anchors": [...]}`

只要满足"覆盖任务要求 + 每条可回源 + 边界诚实"，字段名允许按 `output_contract` 调整。

## 6. 字段命名与术语规范

- 字段名用英文 snake_case 作为机器可读键；`value` 可用中英文混合，优先保留论文原词。
- 缩写首次出现写全称；同义表述归并到 `synonyms`，避免重复条目与自相矛盾。
- 数值写清单位；数字与原文一致，不得四舍五入到改变含义的精度。
- 页码写 **PDF 文件页序**（从 1 开始）；若同时引用正文印刷页码，分别注明，不得混称。
- 定稿前必须用 `scripts/validate_result.py --pages ... --case ...` 核验全部锚点与契约字段，报告保存为 `/app/output/verification.json`，详见 `references/verification.md`。
