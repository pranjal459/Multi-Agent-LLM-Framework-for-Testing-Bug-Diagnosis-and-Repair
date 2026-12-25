"""Replace crashed runs of an experiment with their re-runs, then rebuild tables and charts.

  python tools/merge_results.py results_ollama results_rerun results_ollama_merged

old_dir:   the full experiment (some runs crashed, e.g. an API or encoding error)
new_dir:   a re-run of only those bugs  (python main.py experiment ... --bugs a,b --out new_dir)
out_dir:   merged result
Only rows that crashed in old_dir and exist in new_dir are replaced; everything else is kept.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mas_debugger.evaluate import save, summarise  # noqa: E402


def main(old: str, new: str, out: str) -> int:
    old_d = json.loads((Path(old) / "results.json").read_text(encoding="utf-8"))
    new_rows = {(r["bug"], r["system"], r["repeat"]): r
                for r in json.loads((Path(new) / "results.json").read_text(encoding="utf-8"))["rows"]}
    rows, replaced = [], 0
    for r in old_d["rows"]:
        key = (r["bug"], r["system"], r["repeat"])
        if r["error"] and key in new_rows and not new_rows[key]["error"]:
            rows.append(new_rows[key])
            replaced += 1
        else:
            rows.append(r)
    old_keys = {(r["bug"], r["system"], r["repeat"]) for r in old_d["rows"]}
    added = [r for k, r in new_rows.items() if k not in old_keys]   # e.g. a system that was run separately
    rows += added
    still = sum(1 for r in rows if r["error"])
    meta = {**old_d["meta"], "note": f"{replaced} crashed run(s) replaced by a re-run, {len(added)} run(s) added; {still} still crashed"}
    save(rows, summarise(rows), meta, Path(out))
    print(f"replaced {replaced} crashed run(s), added {len(added)} new run(s); {still} still crashed. Saved to {out}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
