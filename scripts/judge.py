"""对候选 AI 式表达做语境初判：应修改 / 应保留，并给出依据。

用法：
    python judge.py <candidates.json> [--out judgments.json]

candidates.json：
    {"candidates": [{"id": "C01", "text": "候选句", "context": "前后文（可选）"}]}

只给二元判断与依据，不改写原文；证据不足时判「应保留」并标 undetermined。
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

PROTECT_RULES = [
    (r"本文所称|本研究所称|定义为|是指|refers to|defined as", "承担定义功能"),
    (r"首先[^。]{0,40}其次|先[^。]{0,30}再[^。]{0,30}最后|first[^.]{0,60}then", "方法/步骤顺序"),
    (r"在[^。]{0,30}(条件|情况下|队列|模型|小鼠|细胞)|under[^.]{0,40}conditions", "证据适用范围"),
    (r"(单中心|多中心|回顾性|前瞻性|随机|非随机|样本量|随访)", "研究设计边界"),
    (r"(未观察到|未见|无显著|阴性|no significant|did not differ)", "阴性结果"),
    (r"(局限|限制|limitation)[^。]{0,50}(样本|设计|随访|单中心|回顾|外推|随机)", "具体限制"),
    (r"不能排除|尚需|有待|may|could|suggest", "合理的或然限定"),
]

ISSUE_RULES = [
    (r"具有(重要|重大|深远)意义|plays an (important|critical|key) role", "空泛意义表态"),
    (r"众所周知|毋庸置疑|显而易见|it is well known", "无据共识"),
    (r"值得注意的是|综上所述|it is worth noting|it should be noted", "模板化过渡"),
    (r"可能(会)?受到?[^。]{0,20}(多种|各种|未知|其他)[^。]{0,10}(因素|方面)", "无据干扰因素"),
    (r"不能(完全)?排除", "无具体对象的排除"),
    (r"存在(一定|某些|诸多)局限性?", "不指明具体限制"),
    (r"(所有|任何)情况下都", "先立强主张"),
    (r"在一定程度上|从某种意义上|to some extent", "无信息量限定"),
    (r"未来(还)?需要?更多(的)?研究|further studies are (needed|required)", "空泛未来建议"),
    (r"(.)\1{2,}|(.{2,6})\2", "重复/同义反复"),
]


def judge(text: str, context: str = ""):
    protect = [reason for pattern, reason in PROTECT_RULES if re.search(pattern, text + context, re.I)]
    issues = [reason for pattern, reason in ISSUE_RULES if re.search(pattern, text, re.I)]
    if protect and not issues:
        return "应保留", "；".join(protect), "high"
    if protect and issues:
        return "应保留", "保护信号优先：" + "；".join(protect), "medium"
    if issues:
        return "应修改", "；".join(issues), "high" if len(issues) > 1 else "medium"
    return "应保留", "没有足够证据表明构成编辑问题", "low"


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("用法: python judge.py <candidates.json> [--out judgments.json]", file=sys.stderr)
        return 2
    data = common.read_json(args[0])
    candidates = data.get("candidates") if isinstance(data, dict) else data
    rows = []
    for item in candidates or []:
        verdict, reason, confidence = judge(str(item.get("text", "")), str(item.get("context", "")))
        rows.append({"id": item.get("id"), "text": item.get("text"), "verdict": verdict,
                     "context_function": reason, "confidence": confidence,
                     "status": "undetermined" if confidence == "low" else "judged"})
    payload = json.dumps({"judgments": rows}, ensure_ascii=False, indent=2)
    out_index = sys.argv.index("--out") if "--out" in sys.argv else -1
    if out_index > 0 and out_index + 1 < len(sys.argv):
        with open(sys.argv[out_index + 1], "w", encoding="utf-8") as fh:
            fh.write(payload)
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
