#!/usr/bin/env python3
"""Bonus · evaluate ONE adapter (adapted only) on the first N dev tasks, then rebuild the bonus table.

    python steps/5_bonus_eval.py --adapter adapters/r4-lr2e-4 --name r4-lr2e-4 --limit 20
    python steps/5_bonus_eval.py --table-only

The base is NOT re-run: its reference on the same task IDs is recomputed from the main step-3 runs
(results/base-*.json keep per-task pass counts), so every bonus row is compared on identical tasks and k.
"""
import argparse
import json

from _common import ROOT, banner

from labkit import data, evaluate
from labkit.generate import HFBackend

ap = argparse.ArgumentParser()
ap.add_argument("--adapter")
ap.add_argument("--name")
ap.add_argument("--limit", type=int, default=20)
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--batch", type=int, default=4)
ap.add_argument("--table-only", action="store_true")
ap.add_argument("--no-sql", action="store_true", help="skip the SQL regression run (sweeps)")
a = ap.parse_args()
B = ROOT / "results" / "bonus"
(B / "runs").mkdir(parents=True, exist_ok=True)

if not a.table_only:
    dev = [t for t in data.load_tasks() if t["split"] == "dev"]
    pick = lambda c: [t for t in dev if t["contract"] == c][: a.limit]
    be = HFBackend(adapter=str(ROOT / a.adapter))
    out = {"name": a.name, "adapter": a.adapter, "limit": a.limit, "k": a.k}
    meta = ROOT / a.adapter / "train_meta.json"
    if meta.exists():
        m = json.loads(meta.read_text())
        out["train"] = {"config": m["config"], "rows": m["dataset"]["rows"], "trainable_params": m["trainable_params"],
                        "wall_min": round(m["wall_s"] / 60, 1), "final_loss": m["loss_log"][-1]["loss"]}
    for c, mode in (("tool", "zero"),) + ((("sql", "few"),) if not a.no_sql else ()):
        banner(f"{a.name} · {c} · {mode}")
        r = evaluate.run(be, pick(c), c, mode=mode, k=a.k, temperature=a.temperature, batch_size=a.batch, label="live")
        r["name"] = f"{a.name}-{c}-{mode}"
        evaluate.save(r, f"bonus/runs/{a.name}-{c}-{mode}")
        out[c] = {"pass_k": r["pass_k"], "pass1": r["pass1"], "format": r["format"],
                  "tokens_per_solved": r["tokens_per_solved"], "task_ids": r["task_ids"]}
    (B / f"{a.name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def base_ref(name, ids):
    r = json.loads((ROOT / "results" / f"{name}.json").read_text())
    per = r["per_task"]
    return round(sum(per[t] == r["k"] for t in ids) / len(ids), 4)


rows = []
for f in sorted(B.glob("*.json")):
    j = json.loads(f.read_text())
    if "tool" not in j:
        continue
    tr = j.get("train", {}).get("config", {})
    rows.append((j["name"], tr.get("r"), tr.get("alpha"), tr.get("lr"), tr.get("target_modules"), tr.get("contracts"),
                 j.get("train", {}).get("trainable_params"), j.get("train", {}).get("final_loss"),
                 j["tool"]["pass_k"], j.get("sql", {}).get("pass_k"), j.get("sql", {}).get("format"), j["tool"]["task_ids"],
                 j.get("sql", {}).get("task_ids")))
f2 = lambda v: "—" if v is None else f"{v:.2f}"
md = ["# Bonus · adapted trên cùng N dev task đầu, k=3 (base lấy lại từ run chính trên đúng các task đó)", "",
      "| run | r | α | lr | target | contracts | params | loss cuối | tool pass^3 | sql pass^3 | sql format |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]:,} | {r[7]} | {r[8]:.2f} | {f2(r[9])} | {f2(r[10])} |")
if rows:
    ti = rows[0][11]
    si = next((r[12] for r in rows if r[12]), None)
    md += ["", f"Tham chiếu trên cùng {len(ti)} task tool (từ run chính): base zero {base_ref('base-tool-zero', ti):.2f} · "
           f"base few {base_ref('base-tool-few', ti):.2f} · adapted chính r16 lr 2e-4 {base_ref('adapted-tool-zero', ti):.2f}"]
    if si:
        md.append(f"Tham chiếu trên cùng {len(si)} task sql (few): base {base_ref('base-sql-few', si):.2f} · "
                  f"adapted chính {base_ref('adapted-sql-few', si):.2f}")
(B / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
