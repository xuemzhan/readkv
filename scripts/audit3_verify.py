"""校验论文引用的 audit3 数字能从分析结果复现（**接口/骨架**，待真实结果产出后填数）。

输入：`reports/audit3_reanalysis.json`（由 `scripts/audit3_analysis.py` **从 scores.jsonl
重建**，不手写数字）+ 一份 claims 清单（JSON），每条 claim 指向分析结果的 JSON 路径 +
容差 + 论文出处。校验论文/表格中引用的每个 audit3 数字都能从分析结果复现；不重跑任何
统计，不做科学判定。

claims 文件格式（list）：
  [{"name": "...", "paper_ref": "§5.5 Table N", "json_path": "E1_controls.table.0.joint_dual.point",
    "expected": 0.0, "tol": 0.005, "note": "..."}]

用法： python -m scripts.audit3_verify --analysis reports/audit3_reanalysis.json --claims <claims.json>

**当前为骨架**：没有真实 audit3 结果前不填任何数字；`CLAIMS` 为空，`main` 在 claims 为空时
输出 SKELETON_NO_CLAIMS 并返回 0（不伪造校验通过）。真实结果产出后，把论文引用的每个
audit3 数字登记进 claims（不手写 expected 数字——expected 取自最终冻结的分析输出复核）。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ANALYSIS = ROOT / "reports" / "audit3_reanalysis.json"

# 真实结果产出后在此登记论文引用的 audit3 数字；当前为空（不编造）。
CLAIMS: list[dict[str, Any]] = []


def check(name: str, condition: bool, detail: str = "") -> tuple[bool, str]:
    return bool(condition), f"{name}: {detail}"


def resolve_json_path(obj: Any, path: str) -> Any:
    """点分路径 + 整数下标；找不到返回哨兵 MISSING。"""
    cur = obj
    for part in path.split("."):
        if part == "":
            continue
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return MISSING
        elif isinstance(cur, Mapping) and part in cur:
            cur = cur[part]
        else:
            return MISSING
    return cur


class _Missing:
    def __repr__(self) -> str:  # pragma: no cover
        return "MISSING"


MISSING = _Missing()


def verify_claim(claim: Mapping[str, Any], analysis: Any) -> dict[str, Any]:
    name = claim.get("name", claim.get("json_path", "?"))
    path = claim["json_path"]
    got = resolve_json_path(analysis, path)
    result: dict[str, Any] = {"name": name, "json_path": path, "paper_ref": claim.get("paper_ref"),
                              "expected": claim.get("expected"), "got": got if got is not MISSING else None,
                              "found": got is not MISSING}
    if not result["found"]:
        result["passed"] = False; result["reason"] = "json_path not found in analysis"
        return result
    expected = claim.get("expected")
    tol = float(claim.get("tol", 0.0))
    if expected is None:
        result["passed"] = True; result["reason"] = "presence check only"
    elif isinstance(expected, (int, float)) and isinstance(got, (int, float)):
        result["passed"] = abs(float(got) - float(expected)) <= tol
        result["reason"] = f"|got-expected|={abs(float(got) - float(expected))} tol={tol}"
    else:
        result["passed"] = got == expected; result["reason"] = "exact match"
    return result


def verify_all(claims: Sequence[Mapping[str, Any]], analysis: Any) -> dict[str, Any]:
    results = [verify_claim(c, analysis) for c in claims]
    n_fail = sum(1 for r in results if not r["passed"])
    return {"n_claims": len(results), "n_failed": n_fail,
            "all_reproduced": n_fail == 0, "results": results}


def verify_schema(analysis: Any) -> dict[str, Any]:
    """结构性核对：分析输出必须含 §3.2 schema 报告 + exploratory 标记 + 不手写。"""
    ok_schema = isinstance(analysis, Mapping) and "schema_problems" in analysis
    n_schema = analysis.get("n_schema_problems") if isinstance(analysis, Mapping) else None
    return {"analysis_has_schema_report": ok_schema, "n_schema_problems": n_schema,
            "schema_clean": n_schema == 0 if n_schema is not None else None}


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--analysis", default=str(DEFAULT_ANALYSIS))
    p.add_argument("--claims", default=None, help="claims JSON 清单；不给则用内置 CLAIMS（当前为空）")
    args = p.parse_args(argv)
    analysis_path = Path(args.analysis)
    if not analysis_path.exists():
        print(json.dumps({"status": "ANALYSIS_MISSING", "analysis": str(analysis_path),
                          "note": "先运行 scripts/audit3_analysis.py 从 scores.jsonl 重建。"},
                         ensure_ascii=False, indent=2))
        return 2
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    claims = json.loads(Path(args.claims).read_text(encoding="utf-8")) if args.claims else CLAIMS
    schema = verify_schema(analysis)
    if not claims:
        print(json.dumps({"status": "SKELETON_NO_CLAIMS", "schema": schema,
                          "note": "接口/骨架；未登记任何 audit3 数字 claim；不伪造通过。"
                                  "真实结果产出后填 claims。"}, ensure_ascii=False, indent=2))
        return 0
    out = verify_all(claims, analysis)
    print(json.dumps({"status": "OK" if out["all_reproduced"] else "MISMATCH",
                      "schema": schema, **out}, ensure_ascii=False, indent=2))
    return 0 if out["all_reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
