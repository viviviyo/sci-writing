"""sci-writing 回归：五个脚本的最小行为断言。

用法：python tests/test_sci_writing.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
PY = sys.executable


def run(*args):
    proc = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True)
    return proc


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"  ok  {message}")


def test_scan():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "draft.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("本研究可能存在多种未知因素的影响。未观察到显著差异（p=0.42）。")
        proc = run(os.path.join(SCRIPTS, "scan.py"), path, "--json")
        data = json.loads(proc.stdout)
        check(len(data["candidates"]) == 1, "scan 找到 1 个冗余候选")
        check(len(data["protected"]) == 1, "scan 保护 1 个必要限定句")


def test_fidelity():
    with tempfile.TemporaryDirectory() as tmp:
        original = os.path.join(tmp, "a.txt")
        rewrite = os.path.join(tmp, "b.txt")
        with open(original, "w", encoding="utf-8") as fh:
            fh.write("表达量增加 12.5%（p<0.05）[3]。")
        with open(rewrite, "w", encoding="utf-8") as fh:
            fh.write("表达量增加 12.5%（p<0.05）。")
        proc = run(os.path.join(SCRIPTS, "fidelity.py"), original, rewrite)
        data = json.loads(proc.stdout)
        check("citations 丢失" in " ".join(data["hard_issues"]), "fidelity 抓到引文丢失")


def test_boundary():
    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good.json")
        ambiguous = os.path.join(tmp, "ambiguous.json")
        with open(good, "w", encoding="utf-8") as fh:
            json.dump({"request": "把原稿全文忠实地译成英文，保留原意", "attachments": ["source.txt"]}, fh)
        with open(ambiguous, "w", encoding="utf-8") as fh:
            json.dump({"request": "再处理一下", "attachments": []}, fh)
        first = json.loads(run(os.path.join(SCRIPTS, "boundary.py"), good).stdout)["decisions"][0]
        second = json.loads(run(os.path.join(SCRIPTS, "boundary.py"), ambiguous).stdout)["decisions"][0]
        check(first["action"] == "translate" and first["decision"] == "execute", "boundary 识别忠实翻译")
        check(second["decision"] == "clarify", "boundary 对模糊请求要求澄清")


def test_judge():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "candidates.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"candidates": [
                {"id": "C1", "text": "本文所称高比表面积是指 BET 比表面积大于 1000 m2/g。"},
                {"id": "C2", "text": "该结果具有重要意义。"},
            ]}, fh, ensure_ascii=False)
        data = json.loads(run(os.path.join(SCRIPTS, "judge.py"), path).stdout)["judgments"]
        check(data[0]["verdict"] == "应保留", "judge 保护定义句")
        check(data[1]["verdict"] == "应修改", "judge 标出空泛意义表态")


def test_termbase():
    with tempfile.TemporaryDirectory() as tmp:
        terms = [{"id": "T001", "zh": "气体吸附", "en": "gas adsorption", "subfield": "多孔材料",
                  "definition": "气体分子在固体表面的富集", "boundary": "不含化学吸收",
                  "aliases": ["吸附"], "evidence_ids": ["E1"], "status": "collected"}]
        with open(os.path.join(tmp, "terms.json"), "w", encoding="utf-8") as fh:
            json.dump({"terms": terms}, fh, ensure_ascii=False)
        with open(os.path.join(tmp, "evidence.json"), "w", encoding="utf-8") as fh:
            json.dump({"evidence": [{"id": "E1", "source": "s1", "quote": "气体吸附等温线", "locator": "p.3"}]},
                      fh, ensure_ascii=False)
        result = json.loads(run(os.path.join(SCRIPTS, "termbase.py"), "validate", tmp).stdout)
        check(result["status"] == "ok" and result["terms"] == 1, "termbase 校验通过")


def main():
    tests = [test_scan, test_fidelity, test_boundary, test_judge, test_termbase]
    for test in tests:
        print(f"[{test.__name__}]")
        test()
    print(f"\n{len(tests)}/{len(tests)} passed")


if __name__ == "__main__":
    main()
