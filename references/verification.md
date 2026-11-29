# 可重复核验流程

目标：让"每条关键笔记可回源"成为可执行检查，而不是文字自述。

## 1. 建立页级源文本索引

设技能根目录为 `SKILL_DIR=/skills/weekly-skill`，论文真实路径为 `PAPER`：

```bash
python "$SKILL_DIR/scripts/prepare_paper.py" "$PAPER" --out-dir /app/work
```

产物：

- `/app/work/paper-pages.json`：规范源文本。`pages[].page` 是从 1 开始的 **PDF 文件页序**；`pages[].blocks[].block_id` 是脚本按空行块生成的稳定定位符，不冒充出版方段落 ID。
- `/app/work/paper-reading.txt`：带 `===== PDF_PAGE N =====` 标记的阅读顺序文本。
- `/app/work/paper-layout.txt`：保留版面的文本，用于检查双栏顺序、表格与图题。
- `/app/work/outline-candidates.json`：标题候选。**全是启发式候选，必须对照原文复核**，不得直接当作已确认章节。

若状态为 `low_text`，按扫描件流程 OCR；不得根据标题或领域常识补写正文。若 `pdftotext` 不可用，可使用平台 `pdf-text-tool`，但仍须保留页序并生成等价页级文本。

## 2. 使用可机检锚点

每条证据至少包含：

```json
{
  "page": 5,
  "section": "3 Results",
  "block_id": "p005-b02",
  "quote": "从 paper-pages.json 对应块逐字复制的短引文"
}
```

- `quote` 必须逐字来自所标页/块；脚本只统一空白与 PDF 换行连字符，不会容忍改写。
- 跨页结论可用 `"page": "5-6"`，但引文须确实位于该范围。
- 数字结论优先锚到包含该数字的页/块；脚本会检查 claim 中数字是否出现在锚定文本，找不到会警告。

## 3. 工具可用时的核验（不阻塞主任务）

```bash
python "$SKILL_DIR/scripts/validate_result.py" /app/output/result.json \
  --pages /app/work/paper-pages.json \
  --case /input/case.json \
  --report /app/output/verification.json --warn
```

检查内容：

1. 封套结构、状态与 `status_reason`；
2. `case_id` 与输入一致；
3. `output_contract` 声明字段均已覆盖（顶层或 `result` 内均可；空列表/空对象可以是诚实结果，不强迫编造非空内容）；
4. 递归收集所有 `anchor`，检查页码范围、可选 `block_id`、逐字短引文及连续 `evidence_text`；
5. 检查 `coverage.sections / coverage.questions` 状态合法，未覆盖/未回答项给出原因；
6. 论文卡片的研究问题、主要发现、结论、局限、结论前提是否完整；
7. 结论中的数字是否能在锚定文本中找到（警告级）。

退出码：`0` 通过，`1` 有错误或文件不可读，`2` 命令行错误。`verification.json` 记录所有错误、警告与锚点统计，应与 `result.json` 一起保留。

**有引文/页码错误时不得声明 `status=success`。** 能修正就复制正确原文；无法修正就删除该结论，或如实标为 `not_reported` / `uncertain` 并降为 `partial`。

## 4. 人工复核边界

机器只能证明"这段文字在这一页"，不能证明"这段文字足以支持结论"。因此仍需人工或 Agent 对照上下文检查：因果关系是否被误读、图表数值是否张冠李戴、条件与适用范围是否遗漏。机器通过是必要条件，不是正确性的充分条件。
