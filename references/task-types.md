# 任务类型与结果契约

每个案例先读 `task.md` 判断任务类型，`result` 按对应形状输出。封套字段（case_id / status / evidence / uncertainty / sources / change_record）始终齐全。**主任务优先**：只有总结/结构化笔记或 `output_contract` 明确要求时才展开完整 `paper_card`；翻译、问答、提取、核对、知识结构化任务不被迫填写无关卡片字段，但研究问题、关键发现、结论、局限、结论前提等与所答问题直接相关的内容仍须保留。

## 1. 总结 / 结构化笔记（literature_summary / notes）

```json
{
  "paper_card": { "见 output-schema.md 第 2 节" },
  "chapter_notes": [
    { "section_id": "原文编号", "title": "原标题", "page_range": "起止页",
      "purpose": "...", "methods": "...", "results": ["..."],
      "conclusion": "...", "next_link": "...",
      "key_evidence": [ { "claim": "...", "anchor": { "page": 3, "quote": "..." } } ] }
  ]
}
```

完成标准：章节顺序与原文一致；每章四要素齐全；每条结果可回源；结论前提已记录。

## 2. 翻译（translation）

```json
{
  "translation": [
    { "source": "原文段落（原文语言）", "target": "译文",
      "anchor": { "page": 2, "section": "...", "quote": "原文短引" } }
  ]
}
```

要求：原文与译文逐段并列；术语首次出现给"原文 + 中文"；数值/单位不因翻译改变；原文短引文保留作锚点。若为整篇翻译，按章节组织；节选翻译须注明选段范围。

## 3. 问答（qa）

```json
{
  "questions": [
    { "q": "问题原文", "a": "答案", "anchor": { "page": 4, "quote": "..." },
      "confidence": "reported | inferred", "note": "可选，说明推断依据或不能回答的原因" }
  ]
}
```

要求：每个问题独立作答；答案必须有锚点；论文未涉及的问题答 `not_reported` 并说明，绝不编造；有多个证据来源时列出全部。

## 4. 提取 / 核对（extraction / verification）

```json
{
  "items": [
    { "item": "要提取/核对的对象", "value": "从论文找到的值/陈述",
      "anchor": { "page": 5, "quote": "..." },
      "status": "confirmed | not_found | conflicting" }
  ]
}
```

要求：`status` 三态必须准确——原文有且一致 = confirmed；原文没有 = not_found；原文存在但表述冲突 = conflicting（并列冲突片段）。核对任务要逐项比对输入要求与论文原文，不一致如实报告，不迁就。

## 5. 知识结构化（knowledge）

```json
{
  "concepts": [ { "term": "...", "definition": "...", "synonyms": ["..."], "anchor": {...} } ],
  "relations": [ { "from": "...", "to": "...", "type": "使用|比较|优于|支持|矛盾|测量",
                   "direction": "...", "anchor": {...}, "evidence_strength": "reported|inferred" } ]
}
```

要求：概念必须真实出现在论文中，不凭常识补全；关系类型/方向与原文一致；同义/缩写归并到 `synonyms`；每个概念与每条关系都能回到原文位置；不把共现或综述转述当成直接证据。

## 6. 通用兜底

若 `task.md` 未明示类型或要求混合任务，默认执行"总结 / 结构化笔记"并附 `task_answer` 字段回答任务中的具体问题；在 `change_record` 说明选择了哪种形状及原因。`output_contract` 声明的字段名优先于本文件默认字段名。
