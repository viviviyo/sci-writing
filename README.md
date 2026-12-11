# sci-writing · 科研写作六类编辑任务

先认清这一轮让你做什么，再动笔：

- 中英术语库建设与维护
- 讨论起草中的冗余防御性表达预防
- 多轮对话里的任务边界识别与切换
- 圈定句段的保真改写
- AI 特征的语境判别（只判断，不改写）
- 成稿中冗余防御性表达的清理

核心原则：**动作 → 对象 → 版本 → 范围**先判定；必要限定不删；未圈定的段落不动；每一处改动都能回到材料。

> 参赛作品 · 玻尔 Playground 郑大分站赛 第二期 · 科研写作系列

## 快速开始

```bash
pip install -r requirements.txt

# 扫冗余防御性表达（同时标出必须保护的必要限定）
python scripts/scan.py draft.txt --json

# 保真核对：数字/引文/否定/限定是否丢失
python scripts/fidelity.py original.txt rewritten.txt --out fidelity.json

# 判断这一轮的动作/对象/版本/范围
python scripts/boundary.py request.json --out decision.json

# 候选 AI 特征的语境初判
python scripts/judge.py candidates.json --out judgments.json

# 术语库校验 / 正文术语一致性
python scripts/termbase.py validate terms_dir
python scripts/termbase.py apply terms.json manuscript.txt
```

## 目录

```
scripts/
├── common.py     路径探测、容错读文件、result.json
├── scan.py       冗余防御性表达扫描 + 必要限定保护
├── fidelity.py   数字/引文/否定/限定的保真核对
├── boundary.py   动作/对象/版本/范围判定与澄清
├── judge.py      候选表达的语境二元判断
└── termbase.py   术语库校验与正文一致性检查
tests/
└── test_sci_writing.py
```

## 设计约束

- 只做定位、核对与判断；长文写作由模型按 SKILL.md 的规则完成。
- 不联网、不发明引文、不补造术语。
- 只收文本资源；提交包不超过 50 个文件、2 MB。

MIT
