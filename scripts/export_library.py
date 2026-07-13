#!/usr/bin/env python
"""Export the selected factor library and its LLM lineage to champion/library/.

For every factor in champion/research_metrics.json:library the script copies the
factor code, collects its key metrics and static ICIR weight, and climbs the
mutation ancestry through redis (the archive on disk keeps only valid elites;
redis keeps every ancestor including discarded ones) down to the originating
seed. Each hop records the LLM mutation output: archetype, justification and the
list of described changes — the reasoning trail the report cites.

Usage:  .venv/bin/python scripts/export_library.py --exp 11 [--redis-db 11]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import redis

ROOT = Path(__file__).resolve().parent.parent
EXPERIMENTS = ROOT / "experiments"


def _short(uid: str) -> str:
    return uid.split("-")[0][:8]


def _load_all(r: redis.Redis) -> dict[str, dict]:
    """Every program record in the db, keyed by short id."""
    out: dict[str, dict] = {}
    for key in r.scan_iter("alpha_factors:program:*", count=500):
        raw = r.get(key)
        if not raw:
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            continue
        out[_short(rec.get("id", key.decode().rsplit(":", 1)[-1]))] = rec
    return out


def _chain(rec: dict, by_short: dict[str, dict]) -> list[dict]:
    """Primary ancestry (first parent) from the factor up to its seed."""
    chain, seen = [], set()
    node = rec
    while node is not None:
        sid = _short(node.get("id", ""))
        if sid in seen:
            break
        seen.add(sid)
        lin = node.get("lineage") or {}
        meta = node.get("metadata") or {}
        mo = meta.get("mutation_output") or {}
        chain.append({
            "short_id": sid,
            "name": (meta.get("strategy_name")
                     if meta.get("source") == "initial_program" else sid),
            "generation": lin.get("generation"),
            "fitness": (node.get("metrics") or {}).get("fitness"),
            "source": meta.get("source"),
            "archetype": mo.get("archetype"),
            "justification": (mo.get("justification") or "").strip(),
            "changes": [c.get("description", "") for c in mo.get("changes") or []],
            "model": meta.get("mutation_model"),
            "parents": [_short(p) for p in (lin.get("parents") or [])],
        })
        parents = lin.get("parents") or []
        node = by_short.get(_short(parents[0])) if parents else None
    chain.reverse()  # seed first
    return chain


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--redis-db", type=int, default=None)
    ap.add_argument("--redis-port", type=int,
                    default=int(os.environ.get("ALPHA_REDIS_PORT", 6391)))
    args = ap.parse_args()
    db = args.redis_db if args.redis_db is not None else args.exp

    exp_dir = EXPERIMENTS / f"exp_{args.exp}"
    research = json.loads((exp_dir / "champion" / "research_metrics.json").read_text())
    library: list[str] = research["library"]
    icir_w: dict = research.get("library_val_icir", {})
    clusters: dict = research.get("library_clusters", {})
    stage2 = json.loads((exp_dir / "stage2_report.json").read_text()) \
        if (exp_dir / "stage2_report.json").exists() else {}
    s2f = stage2.get("factors", {})

    out_dir = exp_dir / "champion" / "library"
    out_dir.mkdir(parents=True, exist_ok=True)

    r = redis.Redis(port=args.redis_port, db=db)
    by_short = _load_all(r)
    print(f"exp_{args.exp}: {len(by_short)} redis records (db{db}), "
          f"library of {len(library)}")

    lib_rows, summary = [], []
    for fid in library:
        elite = exp_dir / "all_elites" / fid
        metrics = json.loads((elite / "metrics.json").read_text())
        code = (elite / "strategy.py").read_text()
        (out_dir / f"strategy_{fid}.py").write_text(code)

        rec = by_short.get(fid)
        chain = _chain(rec, by_short) if rec else []
        seed = chain[0] if chain else {}
        rec_meta = (rec or {}).get("metadata") or {}
        lib_rows.append({
            "short_id": fid,
            "name": (rec_meta.get("strategy_name")
                     if rec_meta.get("source") == "initial_program" else fid),
            "icir_weight_static": icir_w.get(fid),
            "cluster": clusters.get(fid),
            "generation": (chain[-1].get("generation") if chain else None),
            "seed_ancestor": seed.get("name"),
            "chain_length": len(chain),
            "stage2": {k: s2f.get(fid, {}).get(k) for k in
                       ("ic_tstat_nw", "dsr", "rank_icir_val")},
            "metrics": {k: metrics.get(k) for k in
                        ("fitness", "rank_ic", "rank_icir", "rank_icir_recency",
                         "martin_recency", "ic_tstat", "sharpe", "calmar",
                         "net_pnl", "signal_turnover_ann", "factor_autocorr",
                         "style_max_corr", "coverage", "complexity_score")},
        })
        summary.append({"short_id": fid, "chain_length": len(chain),
                        "seed_ancestor": seed.get("name"),
                        "generations": [c.get("generation") for c in chain],
                        "archetypes": [c.get("archetype") for c in chain
                                       if c.get("archetype")]})

        lines = [f"# Происхождение фактора {fid} (exp_{args.exp})", ""]
        for k, step in enumerate(chain):
            head = f"## Шаг {k}: {step['short_id']}" + (
                f" ({step['name']})" if step['name'] != step['short_id'] else "")
            lines.append(head)
            lines.append(f"- поколение: {step['generation']}; "
                         f"fitness: {step['fitness']}")
            if step["source"] == "initial_program":
                lines.append("- стартовый сид (initial_program)")
            if step.get("archetype"):
                lines.append(f"- архетип мутации: {step['archetype']}"
                             + (f" (модель {step['model']})" if step.get("model") else ""))
            if len(step.get("parents", [])) > 1:
                lines.append(f"- кроссовер, родители: {', '.join(step['parents'])}")
            if step.get("justification"):
                lines.append(f"- обоснование LLM: {step['justification'][:900]}")
            for ch in step.get("changes", []):
                lines.append(f"  - изменение: {ch}")
            lines.append("")
        (out_dir / f"lineage_{fid}.md").write_text("\n".join(lines))
        print(f"  {fid}: chain {len(chain)} steps, seed={seed.get('name')}")

    (out_dir / "library.json").write_text(json.dumps({
        "exp": args.exp, "combiner": research.get("combiner"),
        "book": research.get("book"), "criterion": research.get("criterion"),
        "score_formula": "S_it = sum_k w_kt * z_kit / sum_k |w_kt|; "
                         "w_kt = rolling ICIR (250 bars, min 125, shift 2)",
        "factors": lib_rows}, indent=2, ensure_ascii=False, default=float))
    (out_dir / "lineage_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False))

    readme = [
        f"# Библиотека exp_{args.exp}: лучшая комбинация факторов", "",
        f"Комбайнер: {research.get('combiner')} (книга {research.get('book')}).",
        "Скор бумаги: S_it = sum_k w_kt z_kit / sum_k |w_kt|, где z — z-оценка "
        "фактора в срезе дня (обрезка медиана±3MAD), w_kt — скользящий ICIR "
        "фактора за 250 дней (минимум 125), сдвинутый на 2 дня.", "",
        "Состав (статический ICIR на окне отбора — стартовое приближение веса):", ""]
    for row in lib_rows:
        w = row["icir_weight_static"]
        readme.append(f"- `{row['short_id']}` (поколение {row['generation']}, "
                      f"сид-предок {row['seed_ancestor']}): вес~{w:+.3f}; "
                      f"fitness {row['metrics']['fitness']:+.2f}; "
                      f"код strategy_{row['short_id']}.py; "
                      f"происхождение lineage_{row['short_id']}.md")
    readme += ["", "Применение: scripts/run_stage3.py строит смесь и карточки; "
               "scripts/dump_factor_series.py даёт серию одного фактора.",
               "Полные карточки смеси: ../research_metrics.json (2014–2023) и "
               "../test_metrics.json (2024+)."]
    (out_dir / "README.md").write_text("\n".join(readme))
    print(f"wrote {out_dir}/(library.json, lineage_summary.json, README.md, "
          f"{len(library)} strategy_*.py, {len(library)} lineage_*.md)")


if __name__ == "__main__":
    main()
