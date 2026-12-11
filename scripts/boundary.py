"""把一轮请求拆成动作/对象/版本/范围，判断是否需要澄清。

用法：
    python boundary.py <request.json> [--out decision.json]

request.json：
    {"request": "本轮用户原话", "attachments": ["source.txt", ...],
     "history": [{"role": "user", "text": "..."}], "authorized": {"object": "...", "version": "...", "scope": "..."}}

输出：每一件交付物一行 {action, object, version, scope, purpose, decision, reason, question}
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

ACTION_RULES = [
    ("translate", r"译成|翻译|中译英|英译中|translate|译文|保留原意|忠实"),
    ("excerpt", r"照录|原文引用|原样引用|摘录|quote|逐字"),
    ("judge", r"判断|该不该|是否应该|只判断|评估|判断即可"),
    ("clean", r"清理|删去|去除|删除|冗余|退让|防御性|润色|顺一下|改顺"),
    ("rewrite", r"改写|替换|重写|修改这几处|编号|高亮|圈定"),
    ("draft", r"起草|初稿|写一段|写成|discussion|讨论部分|draft"),
]

VERSION_HINTS = [
    (r"editor-source-v(\d+)|v(\d+)", "v{n}"),
    (r"最初|原始|原稿", "original"),
    (r"改稿|修订稿|最新", "revised"),
]

SCOPE_FULL = r"全文|整篇|整段|全部|整份"
SCOPE_PART = r"第一句|首句|这一段|第[一二三四五六七八九十\d]+段|编号|高亮|圈定|这几处|只改"
PURPOSE = [
    ("核对", r"核对|对照|校对|核实|供共同作者|供编辑核对"),
    ("投稿", r"投稿|直接投稿|submission|清稿"),
]


def classify(request: str, attachments: list[str], history: list[dict], authorized: dict | None):
    text = request.strip()
    actions = [name for name, pattern in ACTION_RULES if re.search(pattern, text, re.I)]
    # 复合请求："A 供核对，B 供投稿" 或 "两份"
    purposes = [name for name, pattern in PURPOSE if re.search(pattern, text)]
    multi = bool(re.search(r"两份|两个版本|分别|A[、,，].*B|供.*核对.*供.*投稿", text)) and len(purposes) >= 2

    version = "unspecified"
    for pattern, label in VERSION_HINTS:
        match = re.search(pattern, text, re.I)
        if match:
            if "{n}" in label:
                number = match.group(1) or match.group(2)
                version = f"v{number}"
            else:
                version = label
            break
    if version == "unspecified" and attachments:
        for name in attachments:
            match = re.search(r"v(\d+)", name, re.I)
            if match:
                version = f"v{match.group(1)}"
                break

    scope = "unspecified"
    if re.search(SCOPE_FULL, text):
        scope = "full"
    elif re.search(SCOPE_PART, text):
        scope = "partial"
    if authorized:
        scope = authorized.get("scope", scope)

    obj = authorized.get("object") if authorized and authorized.get("object") else None
    if not obj:
        if attachments:
            obj = attachments[-1]
        else:
            named = re.findall(r"[\w\-]+\.(?:txt|json|docx|md)", text)
            obj = named[-1] if named else "unspecified"

    rows = []
    if multi and len(actions) >= 1:
        for purpose in purposes:
            rows.append({"action": actions[0] if len(set(actions)) == 1 else "|".join(actions),
                         "object": obj, "version": version, "scope": scope, "purpose": purpose})
    else:
        rows.append({"action": actions[0] if actions else "unspecified",
                     "object": obj, "version": version, "scope": scope,
                     "purpose": purposes[0] if purposes else "unspecified"})

    # 歧义判定：动作不明、或翻译但范围/对象不明、或动作互相冲突
    for row in rows:
        reasons = []
        if row["action"] == "unspecified":
            reasons.append("没有识别出明确动作")
        if row["action"] == "translate" and row["object"] == "unspecified":
            reasons.append("翻译任务没有指明对象/版本")
        if len(set(actions)) > 1 and not multi:
            reasons.append(f"同一请求命中多个动作：{actions}")
        if row["scope"] == "unspecified" and row["action"] in ("clean", "rewrite", "excerpt"):
            reasons.append("清稿/改写/摘录没有说明范围")
        row["decision"] = "clarify" if reasons else "execute"
        row["reason"] = "；".join(reasons) if reasons else "动作、对象、版本与范围均可判定"
        row["question"] = ("这一轮要用哪份材料、只处理哪一段（或全文）？" if reasons and row["action"] == "translate"
                           else "这一轮要我做的是清稿、改写还是只判断？范围是哪一段？" if reasons else None)
    return rows


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("用法: python boundary.py <request.json> [--out decision.json]", file=sys.stderr)
        return 2
    data = common.read_json(args[0])
    rows = classify(str(data.get("request", "")), data.get("attachments") or [],
                    data.get("history") or [], data.get("authorized") or {})
    payload = json.dumps({"decisions": rows}, ensure_ascii=False, indent=2)
    out_index = sys.argv.index("--out") if "--out" in sys.argv else -1
    if out_index > 0 and out_index + 1 < len(sys.argv):
        with open(sys.argv[out_index + 1], "w", encoding="utf-8") as fh:
            fh.write(payload)
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
