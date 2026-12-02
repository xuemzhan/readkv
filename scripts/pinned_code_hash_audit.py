"""Pinned code-hash audit (PI directive 2026-11-27, decision 8).

Records the SHA-256 of every producing code file **at each run's own recorded
commit**, so that reproducibility no longer depends on the moving HEAD.  A drift
field compares that pinned baseline with the current HEAD, but never weakens or
rewrites the existing consistency_check judgement.

Writes only reports/pinned_code_hashes.json (a top-level audit product, authorized
by the real PI).  Does not touch configs/prereg/**, reports/runs/** or any paper.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from readkv.config import ROOT

from scripts.consistency_check import RUN_CODE_PATHS, _producing_paths

CODE_PATHS = _producing_paths(RUN_CODE_PATHS)
OUTPUT_NAME = "pinned_code_hashes.json"


def _git_show(commit: str, rel: str) -> bytes | None:
    if not commit:
        return None
    r = subprocess.run(
        ["git", "show", f"{commit}:{rel}"],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return r.stdout if r.returncode == 0 else None


def _hash_at(commit: str) -> dict[str, str | None]:
    return {
        rel: (hashlib.sha256(blob).hexdigest() if (blob := _git_show(commit, rel)) is not None else None)
        for rel in CODE_PATHS
    }


def _bundle(hashes: dict[str, str | None]) -> str:
    payload = "\n".join(f"{rel}:{hashes.get(rel) or 'MISSING'}" for rel in CODE_PATHS)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _head_hash() -> str:
    r = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return r.stdout.decode().strip() if r.returncode == 0 else ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    reports = ROOT / "reports"
    index_path = reports / "runs_index.json"
    rows: list[dict] = []
    if index_path.exists():
        try:
            rows = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception:
            rows = []

    head = _head_hash()
    head_hashes = _hash_at(head) if head else {}
    head_bundle = _bundle(head_hashes) if head else ""

    runs: dict[str, Any] = {}
    for row in rows:
        run_id = str(row.get("run_id", ""))
        if not run_id or row.get("superseded"):
            continue
        cfg_path = ROOT / "reports" / "runs" / run_id / "config.json"
        if not cfg_path.exists():
            cfg_path = ROOT / "reports" / run_id / "config.json"
        if not cfg_path.exists():
            continue
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        commit = str(cfg.get("git_hash", "") or "")
        if not commit:
            runs[run_id] = {
                "git_hash": "",
                "pinned_bundle_sha256": None,
                "status": "no-git (provenance incomplete; cannot pin)",
            }
            continue
        pinned = _hash_at(commit)
        bundle = _bundle(pinned)
        runs[run_id] = {
            "git_hash": commit,
            "code_sha256": pinned,
            "pinned_bundle_sha256": bundle,
            "matches_head_bundle": (bundle == head_bundle),
            "status": "pinned",
            "note": ("Pinned at the run's own commit. Drift vs HEAD is informational only; "
                     "consistency_check's HEAD-relative field is unchanged."),
        }

    out = Path(args.output) if args.output else reports / OUTPUT_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "file": "reports/pinned_code_hashes.json",
        "generated_date": "2026-11-27",
        "directive": "docs/decisions/pi_directive_2026-11-27.md (decision 8)",
        "head_hash": head,
        "code_paths": list(CODE_PATHS),
        "head": {"code_sha256": head_hashes, "bundle_sha256": head_bundle},
        "runs": runs,
        "summary": {
            "authoritative_runs": len(runs),
            "pinned": sum(v.get("status") == "pinned" for v in runs.values()),
            "no_git": sum(v.get("status", "").startswith("no-git") for v in runs.values()),
            "drift_vs_head": sum(
                v.get("status") == "pinned" and not v.get("matches_head_bundle")
                for v in runs.values()
            ),
        },
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(out), **payload["summary"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
