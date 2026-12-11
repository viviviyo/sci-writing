"""保真核对：比较原文与改写稿，找出数字、引文、否定与限定的丢失/新增。

用法：
    python fidelity.py <原文.txt> <改写稿.txt> [--out fidelity.json]

退出码：0 无硬差异；1 有硬差异（数字或引文丢失、否定反转）。
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

NUM = re.compile(r"\d+(?:\.\d+)?")
CITE = re.compile(r"\[\d+(?:[-,]\d+)*\]|\([A-Z][A-Za-z\-]+(?:\s+et\s+al\.)?,\s*\d{4}\)")
NEG_ZH = re.compile(r"未|不|无|非|没有|不能|未见|缺乏")
NEG_EN = re.compile(r"\b(not|no|never|without|absent|did not|didn't|cannot|can't)\b", re.I)
HEDGE_ZH = re.compile(r"可能|或许|提示|相关|尚需|有待|倾向于|似乎")
HEDGE_EN = re.compile(r"\b(may|might|could|suggest|suggests|associated|possible|likely)\b", re.I)


def tokens(pattern, text):
    return Counter(m.group(0) for m in pattern.finditer(text))


def diff(counter_a, counter_b):
    missing = list((counter_a - counter_b).elements())
    added = list((counter_b - counter_a).elements())
    return missing, added


def compare(original: str, rewrite: str) -> dict:
    result = {"hard_issues": [], "warnings": []}
    for name, pattern in (("numbers", NUM), ("citations", CITE)):
        missing, added = diff(tokens(pattern, original), tokens(pattern, rewrite))
        result[name] = {"missing": missing, "added": added}
        if missing:
            result["hard_issues"].append(f"{name} 丢失：{missing}")
        if added:
            result["warnings"].append(f"{name} 新增：{added}")
    for name, pattern in (("negation_zh", NEG_ZH), ("negation_en", NEG_EN),
                          ("hedge_zh", HEDGE_ZH), ("hedge_en", HEDGE_EN)):
        count_a = len(pattern.findall(original))
        count_b = len(pattern.findall(rewrite))
        result[name] = {"original": count_a, "rewrite": count_b, "delta": count_b - count_a}
        if name.startswith("negation") and count_a and count_b == 0:
            result["hard_issues"].append(f"{name} 全部消失：原文 {count_a} 处，改写 0 处")
        elif name.startswith("negation") and count_a and count_b < count_a:
            result["warnings"].append(f"{name} 减少：{count_a} -> {count_b}")
        if name.startswith("hedge") and count_a and count_b == 0:
            result["warnings"].append(f"{name} 全部消失：{count_a} -> 0")
    result["verdict"] = "pass" if not result["hard_issues"] else "fail"
    return result


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print("用法: python fidelity.py <原文.txt> <改写稿.txt> [--out fidelity.json]", file=sys.stderr)
        return 2
    original = common.read_text(args[0])
    rewrite = common.read_text(args[1])
    result = compare(original, rewrite)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    out_index = sys.argv.index("--out") if "--out" in sys.argv else -1
    if out_index > 0 and out_index + 1 < len(sys.argv):
        with open(sys.argv[out_index + 1], "w", encoding="utf-8") as fh:
            fh.write(payload)
    print(payload)
    return 1 if result["hard_issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
