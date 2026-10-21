"""Build an experiment archive from Redis into experiments/exp_<N>/.

Reads the finished gigaevo run (programs stored at ``<prefix>:program:<uuid>`` as JSON with
id, code, metrics, metadata, lineage, state), writes per-factor folders, ranked buckets
(by Sharpe, RankICIR, IC-decay, Calmar), and a SUMMARY.md. Idempotent: rerun after each
epoch. The orthogonal factor_library (0.70 correlation gate) and the TEST champion are
produced by scripts/run_stage3.py, which re-evaluates the factors to get their return series.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import redis

EXPERIMENTS_DIR = Path("experiments")
_RANK_COLS = ("sharpe", "calmar", "mdd", "rank_ic", "ic_tstat", "rank_icir",
              "ic_decay_horizon", "factor_autocorr", "complexity_score", "coverage")


def _short(pid: str) -> str:
    return pid.split("-")[0][:8]


def load_programs(redis_db: int, prefix: str, *, host: str = os.environ.get("ALPHA_REDIS_HOST", "localhost"),
                  port: int = int(__import__("os").environ.get("ALPHA_REDIS_PORT", "6379"))) -> list[dict]:
    r = redis.Redis(host=host, port=port, db=redis_db, decode_responses=True)
    progs: list[dict] = []
    for key in r.scan_iter(f"{prefix}:program:*"):
        if r.type(key) != "string":
            continue
        try:
            progs.append(json.loads(r.get(key)))
        except (json.JSONDecodeError, TypeError):
            continue
    return progs


def load_done_ids(redis_db: int, prefix: str, *, host: str = os.environ.get("ALPHA_REDIS_HOST", "localhost"),
                  port: int = int(__import__("os").environ.get("ALPHA_REDIS_PORT", "6379"))) -> set[str]:
    """Id программ, когда-либо доведённых до done, плюс текущие члены MAP-Elites архива.

    После redis.resume=true планировщик помечает старые завершённые программы как discarded
    (orphaned-очистка), но множество status:done и архив переживают резюм; фильтр только по
    state=="done" схлопывал дисковый архив (133 -> 23 на exp_7 2026-07-03).
    """
    r = redis.Redis(host=host, port=port, db=redis_db, decode_responses=True)
    ids: set[str] = set(r.smembers(f"{prefix}:status:done"))
    for key in r.scan_iter("*:archive:reverse"):
        if r.type(key) == "hash":
            ids |= set(r.hkeys(key))
    return ids


def _insights_md(p: dict) -> str:
    """How the LLM arrived at this factor, from redis metadata.mutation_output +
    parent_roles + lineage: the mutation archetype, its justification, the insight
    tags it drew on, and each concrete change with its explanation. Seeds get a note."""
    sid = _short(p["id"])
    meta = p.get("metadata", {}) or {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except (ValueError, TypeError):
            meta = {}
    out = [f"# Factor `{sid}` — how the LLM arrived at it", ""]
    if meta.get("source") == "initial_program":
        nm = meta.get("strategy_name") or sid
        out += [f"**Seed factor** (`{nm}`) from the published-alpha pool that bootstraps the "
                "archive. Hand-written, not LLM-evolved.", ""]
        return "\n".join(out) + "\n"
    mo = meta.get("mutation_output")
    if isinstance(mo, str):
        try:
            mo = json.loads(mo)
        except (ValueError, TypeError):
            mo = None
    if not isinstance(mo, dict):
        return "\n".join(out + ["_No mutation record stored for this factor._", ""]) + "\n"
    if mo.get("archetype"):
        out += [f"**Mutation archetype:** {mo['archetype']}", ""]
    roles = meta.get("parent_roles") or {}
    if roles:
        s = lambda x: _short(x) if isinstance(x, str) else x
        parts = []
        if roles.get("exploit"):
            parts.append(f"exploit=`{s(roles['exploit'])}`")
        if roles.get("explore"):
            parts.append(f"explore=`{s(roles['explore'])}`")
        insp = roles.get("inspirations") or []
        if insp:
            parts.append("inspirations=" + ", ".join(f"`{s(i)}`" for i in insp))
        if parts:
            out += ["**Parents:** " + "; ".join(parts), ""]
    if mo.get("justification"):
        out += ["## Why this mutation", str(mo["justification"]).strip(), ""]
    iu = mo.get("insights_used") or []
    if iu:
        out += ["## Insights used", *[f"- {x}" for x in iu], ""]
    changes = mo.get("changes") or []
    if changes:
        out += ["## Concrete changes from the parent"]
        for i, ch in enumerate(changes, 1):
            if isinstance(ch, dict):
                desc, exp = ch.get("description", ""), ch.get("explanation", "")
                out.append(f"{i}. **{desc}**" + (f" — {exp}" if exp else ""))
            else:
                out.append(f"{i}. {ch}")
        out.append("")
    return "\n".join(out) + "\n"


def _write_folder(base: Path, p: dict) -> None:
    d = base / _short(p["id"])
    d.mkdir(parents=True, exist_ok=True)
    (d / "strategy.py").write_text(p.get("code", "") or "")
    (d / "metrics.json").write_text(json.dumps(p.get("metrics", {}), indent=2, sort_keys=True))
    (d / "metadata.json").write_text(json.dumps(p.get("metadata", {}), indent=2, default=str))
    (d / "insights.md").write_text(_insights_md(p))
    lineage = p.get("lineage")
    if lineage:
        (d / "lineage.json").write_text(json.dumps(lineage, indent=2, default=str))


def _name(p: dict) -> str:
    meta = p.get("metadata", {}) or {}
    if meta.get("source") == "initial_program":
        return meta.get("strategy_name") or _short(p["id"])
    return meta.get("archetype") or _short(p["id"])


def _source(p: dict) -> str:
    return "seed" if (p.get("metadata", {}) or {}).get("source") == "initial_program" else "evolved"


def build(exp_id: int, *, redis_db: int, prefix: str = "alpha_factors",
          primary: str = "fitness", top: int = 15) -> Path:
    """Read the run from Redis and write experiments/exp_<exp_id>/. Returns the archive path."""
    if primary == "objective":
        primary = "fitness"  # stable engine/archive field
    programs = load_programs(redis_db, prefix)
    done_ids = load_done_ids(redis_db, prefix)
    valid = [p for p in programs
             if (p.get("state") == "done" or p.get("id") in done_ids)
             and float((p.get("metrics") or {}).get("is_valid", 0)) == 1.0]

    out = EXPERIMENTS_DIR / f"exp_{exp_id}"
    out.mkdir(parents=True, exist_ok=True)
    # Rewrite only the buckets this script owns: keep champion/ (run_stage3), stage2 reports,
    # any run/watcher logs a launcher placed next to the archive, and NFS silly-rename ghosts
    # (.nfs*: a deleted file some tail/process still holds open; unlink raises EBUSY).
    # run_meta.json это ПАСПОРТ прогона: коммит, отпечаток панели и параметры запуска,
    # записанные лончером ДО эволюции. Он не принадлежит этому скрипту, а до 2026-07-29
    # попадал под очистку и удалялся первым же шагом постобработки: у exp_90 и exp_106
    # паспорта на диске не осталось, хотя лончер их писал. Без него прогон нельзя привязать
    # к состоянию кода и данных, то есть серия сравниваемых прогонов теряет смысл.
    _OWNED = {"all_elites", "00_top_objective", "00_top_fitness", "01_top_sharpe", "02_top_rank_icir",
              "03_slow_decay", "04_top_calmar"}
    for child in list(out.iterdir()):
        if child.name not in _OWNED:
            continue
        try:
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        except OSError:
            continue  # busy on NFS; the folder rewrite below overwrites content anyway

    for p in valid:
        _write_folder(out / "all_elites", p)

    # Run-level meta for Stage 2/3: n_trials for the Deflated Sharpe correction must count
    # every candidate the evolution evaluated, not the archive slice someone loads later.
    sharpes = [float((p.get("metrics") or {}).get("sharpe", 0.0)) for p in valid]
    (out / "exp_meta.json").write_text(json.dumps({
        "programs_stored": len(programs),
        "valid_factors": len(valid),
        "seeds": sum(1 for p in valid if _source(p) == "seed"),
        "evolved": sum(1 for p in valid if _source(p) != "seed"),
        "valid_sharpes_annualized": sharpes,
    }, indent=2))

    def ranked(key: str, reverse: bool = True) -> list[dict]:
        return sorted(valid, key=lambda p: float((p.get("metrics") or {}).get(key, -1e18)), reverse=reverse)

    buckets = {
        "00_top_objective": ("fitness", True),
        "01_top_sharpe": ("sharpe", True),
        "02_top_rank_icir": ("rank_icir", True),
        "03_slow_decay": ("ic_decay_horizon", True),
        "04_top_calmar": ("calmar", True),
    }
    for bucket, (key, rev) in buckets.items():
        for p in ranked(key, rev)[:top]:
            _write_folder(out / bucket, p)

    _write_summary(out, exp_id, programs, valid, ranked(primary)[:top], primary)
    return out


def _niche_coverage(valid: list[dict]) -> dict | None:
    """Занятые клетки архива против ДОСТИЖИМЫХ, а не номинальных (П-22).

    После преобразования Розенблатта оси равномерны на [0, 1], но занятая область всё
    равно не заполняет куб целиком: клетка, в которую не попадает ни один фактор опорной
    выборки пула, недостижима по построению метрик, и держать её в знаменателе значит
    занижать покрытие любым способом. Число достижимых клеток измерено на опорной выборке
    и лежит в foundation/behavior_knots.json.

    Геометрия сетки берётся из ALPHA_MAP_RESOLUTIONS ("8,10,6" по умолчанию, как в
    algorithm=factor_3d_roles_wide). Без замороженных узлов возвращается None: оси тогда
    сырые, и сравнивать нечего.
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from foundation.behavior_axes import AXES, load_knots, reachable_cells

    if not load_knots():
        return None
    try:
        res = tuple(int(x) for x in os.environ.get("ALPHA_MAP_RESOLUTIONS", "8,10,6").split(","))
    except ValueError:
        res = (8, 10, 6)
    if len(res) != len(AXES):
        res = (8, 10, 6)
    occupied, counted = set(), 0
    for p in valid:
        m = p.get("metrics") or {}
        try:
            u = [float(m[a]) for a in AXES]
        except (KeyError, TypeError, ValueError):
            continue
        # архив, снятый ДО П-22, несёт оси в исходных единицах (горизонт до 40 баров,
        # автокорреляция от -1): такие значения в кубе не лежат и в счёт не идут
        if any(x != x or not (0.0 <= x <= 1.0) for x in u):
            continue
        counted += 1
        occupied.add(tuple(min(int(x * r), r - 1) for x, r in zip(u, res)))
    if not occupied or counted < 0.5 * max(1, len(valid)):
        return None
    reach = max(1, reachable_cells(res))
    nominal = 1
    for r in res:
        nominal *= r
    return {"occupied": len(occupied), "reachable": reach, "nominal": nominal,
            "frac_reachable": len(occupied) / reach, "resolutions": list(res)}


def _write_summary(out: Path, exp_id: int, programs: list[dict], valid: list[dict],
                   top: list[dict], primary: str) -> None:
    seeds = [p for p in valid if _source(p) == "seed"]
    mutants = [p for p in valid if _source(p) != "seed"]
    best = max(valid, key=lambda p: float((p.get("metrics") or {}).get(primary, -1e18)), default=None)

    lines = [
        f"# Experiment exp_{exp_id}",
        "",
        f"- programs stored: {len(programs)}",
        f"- valid factors: {len(valid)}  (seeds {len(seeds)}, evolved {len(mutants)})",
    ]
    if best is not None:
        bm = best.get("metrics", {})
        # FetchMetrics stores metric values as strings; coerce before formatting
        lines.append(f"- best {primary}: {float(bm.get(primary, 0.0)):.3f}  ({_name(best)}, {_source(best)})")
    cov = _niche_coverage(valid)
    if cov:
        lines.append(
            f"- покрытие ниш: {cov['occupied']} клеток из {cov['reachable']} достижимых "
            f"({cov['frac_reachable']:.0%}); номинальный размер сетки {cov['nominal']} "
            f"(П-22: знаменатель это достижимые клетки, а не номинальные)")
    label = "целевой оценке" if primary == "fitness" else primary
    lines += ["", f"## Лучшие {len(top)} по {label}", "",
              "| # | id | source | name | целевая оценка | pnl | sharpe | calmar | mdd | sortino | rank_ic | ic_tstat | decay | autoc | cplx | cov |",
              "|---|----|--------|------|---------|-----|--------|--------|-----|---------|---------|----------|-------|-------|------|-----|"]
    for i, p in enumerate(top, 1):
        m = p.get("metrics", {})
        g = lambda k, d=0.0: float(m.get(k, d))
        lines.append(
            f"| {i} | {_short(p['id'])} | {_source(p)} | {_name(p)} | {g('fitness'):+.3f} | "
            f"{g('net_pnl'):+.1%} | {g('sharpe'):+.3f} | {g('calmar'):+.3f} | {g('mdd'):.3f} | "
            f"{g('sortino'):+.2f} | {g('rank_ic'):+.4f} | {g('ic_tstat'):.2f} | "
            f"{g('ic_decay_horizon'):.1f} | {g('factor_autocorr'):.3f} | "
            f"{g('complexity_score'):.0f} | {g('coverage'):.2f} |")
    (out / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an alpha-factor experiment archive.")
    parser.add_argument("--exp", type=int, required=True, help="experiment id")
    parser.add_argument("--redis-db", type=int, default=int(os.environ.get("ALPHA_REDIS_DB", "12")))
    parser.add_argument("--prefix", default="alpha_factors", help="Redis key prefix")
    parser.add_argument("--primary", default="objective",
                        help="ranking metric: objective uses the configured search criterion")
    parser.add_argument("--top", type=int, default=15)
    args = parser.parse_args()
    build(args.exp, redis_db=args.redis_db, prefix=args.prefix, primary=args.primary, top=args.top)


if __name__ == "__main__":
    main()
