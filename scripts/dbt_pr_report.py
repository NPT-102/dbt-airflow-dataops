"""
Build a Markdown report of a dbt build for a pull request comment.

Reads dbt/target/run_results.json (+ manifest.json for model layers) and prints:
  - totals by status (pass / warn / error / fail / skip)
  - every model with its layer, status and run time
  - tests that did not pass, with failure counts
  - the dbt files changed by the PR (passed as extra arguments)

Usage:
    python scripts/dbt_pr_report.py dbt/target [changed_file ...] > report.md
"""

import json
import sys
from collections import Counter
from pathlib import Path

MARKER = "<!-- dbt-pr-report -->"
ICONS = {
    "success": "✅",
    "pass": "✅",
    "warn": "⚠️",
    "error": "❌",
    "fail": "❌",
    "skipped": "⏭️",
}


def load(target, name):
    path = Path(target) / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "dbt/target"
    changed = [f for f in sys.argv[2:] if f.strip()]
    results = load(target, "run_results.json")
    manifest = load(target, "manifest.json") or {"nodes": {}}

    print(MARKER)
    print("## 🤖 dbt build report")
    if results is None:
        print("\n❌ Không tìm thấy `run_results.json`: dbt build không chạy tới cuối.")
        return

    rows = results["results"]
    counts = Counter(r["status"] for r in rows)
    elapsed = results.get("elapsed_time", 0)
    summary = " · ".join(
        f"{ICONS.get(k, '')} {k}: **{v}**" for k, v in sorted(counts.items())
    )
    print(f"\n{summary} · ⏱️ {elapsed:.0f}s\n")

    models = [r for r in rows if r["unique_id"].startswith("model.")]
    if models:
        print("| Model | Layer | Kết quả | Thời gian |")
        print("|---|---|---|---:|")
        for r in sorted(models, key=lambda x: x["unique_id"]):
            node = manifest["nodes"].get(r["unique_id"], {})
            layer = (node.get("fqn") or ["", "", "?"])[-2]
            name = r["unique_id"].split(".")[-1]
            icon = ICONS.get(r["status"], "")
            print(
                f"| `{name}` | {layer} | {icon} {r['status']} | {r['execution_time']:.1f}s |"
            )

    tests = [r for r in rows if r["unique_id"].startswith("test.")]
    bad = [r for r in tests if r["status"] != "pass"]
    print(f"\n**Tests:** {len(tests) - len(bad)}/{len(tests)} pass")
    if bad:
        print("\n| Test | Kết quả | Số dòng lỗi |")
        print("|---|---|---:|")
        for r in bad:
            name = r["unique_id"].split(".")[2]
            failures = r.get("failures") or 0
            print(
                f"| `{name}` | {ICONS.get(r['status'], '')} {r['status']} | {failures} |"
            )

    if changed:
        print("\n<details><summary>File dbt thay đổi trong PR này</summary>\n")
        for f in changed:
            print(f"- `{f}`")
        print("\n</details>")


if __name__ == "__main__":
    main()
