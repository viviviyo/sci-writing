"""扫描正文中的冗余防御性表达，并标出必须保护的必要限定。

用法：
    python scan.py <正文.txt> [--json] [--out scan.json]

输出：候选句（可清理）、保护句（不得清理）与匹配到的模式。
只做定位，不自动改写；最终是否删改由人/模型按 SKILL.md 的判定表复核。
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

REDUNDANT = [
    (r"可能(会)?(受到|受)?[^。；\n]{0,20}(多种|各种|未知|其他)[^。；\n]{0,12}(因素|方面|影响)", "无据的干扰因素"),
    (r"由于[^。；\n]{0,20}(复杂|局限|限制)[^。；\n]{0,20}", "空泛的复杂性表态"),
    (r"不能(完全)?排除[^。；\n]{0,24}", "无具体对象的排除声明"),
    (r"值得注意的是[，,]?", "模板化过渡"),
    (r"综上所述[，,]?", "模板化总结"),
    (r"众所周知[，,]?", "无据的共识声明"),
    (r"具有(重要|重大|深远)意义", "空泛意义表态"),
    (r"(有|还)待(进一步|深入)[^。；\n]{0,16}", "无具体问题的未来建议"),
    (r"未来(还)?需要?更多(的)?研究", "空泛未来建议"),
    (r"存在(一定|某些|诸多)局限性?", "不指明具体限制的局限声明"),
    (r"在一定程度上", "无信息量的程度限定"),
    (r"从某种意义上(说|讲)?", "无信息量的范围限定"),
    (r"不可否认|毋庸置疑|显而易见", "无据强调"),
    (r"(所有|任何)情况下都", "先立强主张"),
    (r"it is worth noting that", "template transition"),
    (r"it should be noted that", "template transition"),
    (r"may be affected by (multiple|various|unknown) factors", "unsupported confounders"),
    (r"cannot be completely ruled out", "unsupported exclusion"),
    (r"plays an (important|critical|key) role", "vague significance"),
    (r"further studies are (needed|required)", "vague future work"),
    (r"to some extent", "empty degree hedge"),
    (r"it is well known that", "unsupported consensus"),
]

PROTECT = [
    (r"\d+(\.\d+)?\s*(%|mg|g|kg|mL|µL|μL|h|min|s|d|week|month|year|岁|例|只|n\s*=)", "含具体数值与单位"),
    (r"\[\d+(?:[-,]\d+)*\]|\([A-Z][A-Za-z\-]+,\s*\d{4}\)", "含引文落点"),
    (r"(单中心|多中心|回顾性|前瞻性|随机|非随机|双盲|样本量|队列)", "含研究设计/样本边界"),
    (r"(未观察到|未见|无显著|阴性结果|no significant|did not differ)", "含阴性结果"),
    (r"(局限性|限制|limitation)[^。；\n]{0,40}(样本|设计|随访|单中心|回顾|外推|随机)", "指明了具体限制"),
    (r"(在|under|in)[^。；\n]{0,30}(条件|情况下|队列|模型|小鼠|细胞)", "含适用范围/条件"),
    (r"本文所称|本研究所称|defined as|refers to", "承担定义功能"),
    (r"首先[^。；\n]{0,30}其次|先[^。；\n]{0,30}再[^。；\n]{0,30}最后", "方法顺序"),
]

SENTENCE_SPLIT = re.compile(r"(?<=[。！？!?；;])|(?<=\.)\s+(?=[A-Z])")


def split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in SENTENCE_SPLIT.split(text) if p and p.strip()]
    return parts or [text.strip()]


def scan(text: str) -> dict:
    sentences = split_sentences(text)
    candidates, protected = [], []
    offset = 0
    for index, sentence in enumerate(sentences):
        matched = []
        for pattern, reason in REDUNDANT:
            for match in re.finditer(pattern, sentence, re.I):
                matched.append({"text": match.group(0), "reason": reason})
        guards = []
        for pattern, reason in PROTECT:
            if re.search(pattern, sentence, re.I):
                guards.append(reason)
        record = {"index": index, "sentence": sentence, "offset": offset,
                  "matches": matched, "protected": bool(guards), "protection": guards}
        if guards:
            protected.append(record)
        elif matched:
            candidates.append(record)
        offset += len(sentence)
    return {"sentences": len(sentences), "candidates": candidates, "protected": protected}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("用法: python scan.py <正文.txt> [--json] [--out scan.json]", file=sys.stderr)
        return 2
    text = common.read_text(args[0])
    result = scan(text)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    out_index = sys.argv.index("--out") if "--out" in sys.argv else -1
    if out_index > 0 and out_index + 1 < len(sys.argv):
        with open(sys.argv[out_index + 1], "w", encoding="utf-8") as fh:
            fh.write(payload)
    print(payload if "--json" in sys.argv or out_index > 0 else
          f"候选 {len(result['candidates'])} 句，保护 {len(result['protected'])} 句")
    return 0


if __name__ == "__main__":
    sys.exit(main())
