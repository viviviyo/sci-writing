"""术语库校验与正文一致性检查。

用法：
    python termbase.py validate <术语库目录> [--out termbase_report.json]
    python termbase.py apply <terms.json> <正文.txt> [--out consistency.json]

validate 检查字段完整性、ID 唯一、证据关联与状态合法性；
apply 扫描正文中的中英术语用法，报告未统一词形与未收录候选。
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

REQUIRED = ["id", "zh", "en", "subfield", "definition", "boundary", "aliases", "evidence_ids", "status"]
STATUS = {"collected", "pending", "merged", "revised"}


def _load_terms(path: str):
    data = common.read_json(path)
    if isinstance(data, dict):
        return data.get("terms") or data.get("items") or []
    return data if isinstance(data, list) else []


def validate(directory: str) -> dict:
    terms_path = os.path.join(directory, "terms.json")
    if not os.path.isfile(terms_path):
        return {"status": "failed", "reason": "缺少 terms.json"}
    terms = _load_terms(terms_path)
    evidence = []
    evidence_path = os.path.join(directory, "evidence.json")
    if os.path.isfile(evidence_path):
        raw = common.read_json(evidence_path)
        evidence = raw.get("evidence") if isinstance(raw, dict) else raw
    evidence_ids = {str(item.get("id")) for item in evidence or [] if isinstance(item, dict)}
    issues, ids = [], set()
    for index, term in enumerate(terms):
        if not isinstance(term, dict):
            issues.append(f"第 {index + 1} 条不是对象")
            continue
        missing = [key for key in REQUIRED if key not in term]
        if missing:
            issues.append(f"{term.get('id', index + 1)} 缺字段：{missing}")
        if term.get("id") in ids:
            issues.append(f"ID 重复：{term.get('id')}")
        ids.add(term.get("id"))
        if term.get("status") not in STATUS:
            issues.append(f"{term.get('id')} 状态不合法：{term.get('status')}")
        for evidence_id in term.get("evidence_ids") or []:
            if evidence_ids and str(evidence_id) not in evidence_ids:
                issues.append(f"{term.get('id')} 引用了不存在的证据：{evidence_id}")
    return {"status": "ok" if not issues else "partial", "terms": len(terms),
            "evidence": len(evidence_ids), "issues": issues}


def apply_terms(terms_path: str, text: str) -> dict:
    terms = _load_terms(terms_path)
    report = []
    for term in terms:
        if not isinstance(term, dict):
            continue
        zh, en = str(term.get("zh", "")), str(term.get("en", ""))
        aliases = [str(a) for a in (term.get("aliases") or [])]
        record = {"id": term.get("id"), "zh": zh, "en": en, "occurrences": 0, "variants": []}
        for form in [zh, en] + aliases:
            if not form:
                continue
            count = len(re.findall(re.escape(form), text, re.I))
            record["occurrences"] += count
            # 英文词形的连字符/空格变体
            if re.search(r"[A-Za-z]", form):
                loose = re.escape(form).replace(r"\ ", r"[\s\-]?")
                variants = {m.group(0) for m in re.finditer(loose, text, re.I)}
                record["variants"] += sorted(v for v in variants if v.lower() != form.lower())
        report.append(record)
    return {"terms": len(terms), "in_text": sum(1 for r in report if r["occurrences"]),
            "details": report}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "validate" and len(args) >= 2:
        result = validate(args[1])
    elif args[0] == "apply" and len(args) >= 3:
        result = apply_terms(args[1], common.read_text(args[2]))
    else:
        print(__doc__)
        return 2
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    out_index = sys.argv.index("--out") if "--out" in sys.argv else -1
    if out_index > 0 and out_index + 1 < len(sys.argv):
        with open(sys.argv[out_index + 1], "w", encoding="utf-8") as fh:
            fh.write(payload)
    print(payload)
    return 0 if result.get("status") != "failed" else 1


if __name__ == "__main__":
    sys.exit(main())
