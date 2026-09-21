#!/usr/bin/env python
"""exp34: гейт паритета, структура наборов на FIT, оценка на VAL и вердикт.

Предрегистрация — `docs/protocol/exp34_diversity_selection.md`.

Порядок жёсткий и в этом весь смысл: П-0 доказывает, что вычислительный путь совпадает
с exp33 (иначе переиспользовать его нуль незаконно); стадия A смотрит только на FIT и
решает, делает ли селектор то, что обещает; стадия B трогает VAL только если стадия A
пройдена. Правило решения записано в протоколе ДО первого числа с VAL.

Нуль не пересчитывается: 499 значений `T(random-30)` и их дневные ряды берутся из
`experiments/exp33_feature_pruning/z2_primary/`. Каталог exp33 открыт только на чтение.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp34_run.py --stage all
    PYTHONPATH=src .venv/bin/python scripts/exp34_run.py --stage a
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp33_feature_sets as fs33
import exp34_selectors as sel

OUT = sel.OUT
STAGE_A, STAGE_B = OUT / "stage_a", OUT / "stage_b"
LEDGER = OUT / "ledger.jsonl"
ARM = "equal_rank"
GATE_ALPHA = 0.05


# ---------------------------------------------------------------------------
# общее
# ---------------------------------------------------------------------------

def load_sets() -> dict[str, dict]:
    if not sel.SETS.is_file():
        raise SystemExit("нет feature_sets.json — сначала `scripts/exp34_selectors.py --build`")
    return {r["set_id"]: r for r in json.loads(sel.SETS.read_text())["sets"]}


def exp33_sets() -> dict[str, dict]:
    path = fs33.OUT / "feature_sets_primary.json"
    return {r["set_id"]: r for r in json.loads(path.read_text())["sets"]}


def fingerprint(library: str) -> dict:
    from foundation.eval_protocol import EVAL_PROTOCOL

    return {"panel": fs33.PANEL_DIR.name, "library": library[:8],
            "sets_sha256": fs33.read_sha(sel.SETS),
            "exp33_primary_sets_sha256": fs33.read_sha(fs33.OUT / "feature_sets_primary.json"),
            "exp33_wides_sha256": fs33.sha256_file(fs33.OUT / "wides.sha256"),
            "eval_protocol": EVAL_PROTOCOL.fingerprint()}


def read_ledger() -> dict:
    if not LEDGER.is_file():
        return {}
    return {(r["arm"], r["set_id"]): r
            for r in (json.loads(ln) for ln in LEDGER.read_text().splitlines() if ln.strip())}


def write_ledger(records: dict) -> None:
    fs33.write_atomic(LEDGER, "".join(
        json.dumps(records[k], ensure_ascii=False) + "\n" for k in sorted(records)))


def null_rankic() -> pd.DataFrame:
    """Дневные RankIC 499 случайных наборов K=30 из З-2 exp33 (только чтение)."""
    daily = pd.read_csv(fs33.STAGE_DIR["z2"] / "rankic_daily.csv", parse_dates=["begin"])
    daily = daily.set_index("begin")
    cols = [f"{ARM}__{fs33.set_id('random', fs33.PRIMARY_K, s)}" for s in range(fs33.PRIMARY_SEEDS)]
    missing = [c for c in cols if c not in daily.columns]
    if missing:
        raise SystemExit(f"в нуле exp33 нет {len(missing)} колонок, первая {missing[0]}")
    return daily[cols]


# ---------------------------------------------------------------------------
# П-0: гейт паритета
# ---------------------------------------------------------------------------

def run_p0(ctx) -> bool:
    import exp33_run as e33
    from factor_research import exp_stats

    fids, corr = sel.corr_fit(ctx)
    pos = {f: i for i, f in enumerate(fids)}
    checks = {}

    # п.1: атом equal_rank x icir_K30 совпадает с опубликованным рядом exp33
    icir30 = exp33_sets()[fs33.set_id("icir", fs33.PRIMARY_K)]["fids"]
    _row, rankic, _scores, _ = e33.evaluate_atom(ctx, ARM, icir30)
    ref = pd.read_csv(fs33.STAGE_DIR["z2"] / "rankic_daily.csv",
                      parse_dates=["begin"]).set_index("begin")[f"{ARM}__icir_K30"]
    delta = float(np.abs(rankic.reindex(ref.index).to_numpy() - ref.to_numpy()).max())
    checks["atom_vs_exp33"] = {"max_abs_delta": delta, "n_bars": int(len(ref)),
                               "passed": delta <= 1e-12}

    # п.2: векторизованный RankIC против exp_stats.daily_rankic НА ОДНОМ композите
    inp = sel.rankic_inputs(ctx)
    comp = e33.equal_rank_composite(ctx, icir30)
    same = comp.reindex(index=inp["dates"], columns=ctx.fwd_fit.columns).to_numpy(dtype=float)
    v_ref = exp_stats.daily_rankic(comp, ctx.fwd, inp["dates"]).to_numpy()
    v_same = sel.fast_rankic_series(same, inp)
    v_search = sel.fast_rankic_series(
        inp["terms"][[pos[f] for f in icir30]].sum(axis=0), inp)
    d_same = float(np.nanmax(np.abs(v_same - v_ref)))
    checks["fast_rankic"] = {
        "max_abs_delta_same_composite": d_same, "passed": d_same <= 1e-12,
        "mean_shift_search_composite": float(np.nanmean(v_search) - np.nanmean(v_ref)),
        "bars_flipped_by_tie": int((np.abs(v_search - v_ref) > 1e-9).sum()),
        "note": "поисковый композит копится numpy-суммой, эталонный — цепочкой "
                "Series.add с делением на K; разный порядок округления переворачивает "
                "единичные ничьи в ранге. На вердикт не влияет: стадия B считается "
                "кодом exp33"}

    # п.3: матрица корреляций воспроизводит set_structure.csv всех 700 наборов exp33
    struct33 = pd.read_csv(fs33.STAGE_DIR["z0"] / "set_structure.csv").set_index("set_id")
    e33_sets, worst = exp33_sets(), {}
    for sid, rec in e33_sets.items():
        got = sel.set_structure(corr, pos, rec["fids"])
        for key, val in got.items():
            worst[key] = max(worst.get(key, 0.0), abs(val - float(struct33.loc[sid, key])))
    d_struct = max(worst.values())
    checks["corr_vs_exp33"] = {"n_sets": len(e33_sets), "max_abs_delta": d_struct,
                               "by_metric": worst, "passed": d_struct <= 1e-9}

    passed = all(c["passed"] for c in checks.values())
    fs33.write_atomic(OUT / "parity_check.json", json.dumps(
        {"passed": passed, "checks": checks, "fp": fingerprint(ctx.library_fingerprint)},
        ensure_ascii=False, indent=1, default=float))
    print(f"[П-0] паритет: {'ПРОЙДЕН' if passed else 'ПРОВАЛЕН'}", flush=True)
    for name, chk in checks.items():
        print(f"  {name}: {json.dumps(chk, ensure_ascii=False, default=float)}", flush=True)
    return passed


# ---------------------------------------------------------------------------
# стадия A: структура наборов на FIT
# ---------------------------------------------------------------------------

def _fit_rankic(inp: dict, pos: dict[str, int], fids: list[str]) -> float:
    """Средний дневной RankIC композита equal_rank на FIT — диагностика, не гейт."""
    return sel.fast_mean_rankic(inp["terms"][[pos[f] for f in fids]].sum(axis=0), inp)


def run_a(ctx) -> bool:
    fids, corr = sel.corr_fit(ctx)
    pos = {f: i for i, f in enumerate(fids)}
    sets = load_sets()
    struct33 = pd.read_csv(fs33.STAGE_DIR["z0"] / "set_structure.csv")
    random33 = struct33[struct33["rule"] == "random"]

    # Случайный уровень RankIC на FIT exp33 не считал: его z0 остановился на статистиках
    # отдельных факторов. Здесь он нужен, чтобы разрыв «подгонка на FIT против переноса
    # на VAL» был виден числом. Всё на FIT, look-ahead нет; 679 наборов x 7 мс.
    inp = sel.rankic_inputs(ctx)
    e33_sets = exp33_sets()
    fit_null: dict[int, np.ndarray] = {}
    for k in sel.K_LEVELS:
        ids = [sid for sid, r in e33_sets.items() if r["rule"] == "random" and r["K"] == k]
        fit_null[k] = np.array([_fit_rankic(inp, pos, e33_sets[sid]["fids"])
                                for sid in sorted(ids)])
    print(f"  FIT-уровень random посчитан: "
          f"{ {k: len(v) for k, v in fit_null.items()} }", flush=True)

    rows = []
    for sid, rec in sets.items():
        got = sel.set_structure(corr, pos, rec["fids"])
        null = random33[random33["K"] == rec["K"]]["effective_rank"].to_numpy()
        n = len(null)
        fit_ic = _fit_rankic(inp, pos, rec["fids"])
        fnull = fit_null[rec["K"]]
        rows.append({"set_id": sid, "rule": rec["rule"], "K": rec["K"], **got,
                     "n_random": n,
                     "random_eff_rank_mean": float(null.mean()),
                     "random_eff_rank_p95": float(np.quantile(null, 0.95)),
                     "p_plus_eff_rank": float((1 + int((null >= got["effective_rank"]).sum()))
                                              / (n + 1)),
                     "p_minus_eff_rank": float((1 + int((null <= got["effective_rank"]).sum()))
                                               / (n + 1)),
                     "fit_mean_rankic": fit_ic,
                     "random_fit_rankic_mean": float(fnull.mean()),
                     "p_plus_fit_rankic": float((1 + int((fnull >= fit_ic).sum()))
                                                / (len(fnull) + 1))})
    frame = pd.DataFrame(rows).sort_values(["rule", "K"], ascending=[True, False])
    STAGE_A.mkdir(parents=True, exist_ok=True)
    fs33.write_atomic(STAGE_A / "set_structure.csv", frame.to_csv(index=False))

    primary = frame[(frame["rule"] == sel.PRIMARY_SELECTOR)
                    & (frame["K"] == sel.PRIMARY_K)].iloc[0]
    passed = bool(primary["p_plus_eff_rank"] <= GATE_ALPHA)
    gate = {"selector": sel.PRIMARY_SELECTOR, "K": sel.PRIMARY_K,
            "effective_rank": float(primary["effective_rank"]),
            "random_mean": float(primary["random_eff_rank_mean"]),
            "random_p95": float(primary["random_eff_rank_p95"]),
            "n_random": int(primary["n_random"]),
            "p_plus_eff_rank": float(primary["p_plus_eff_rank"]),
            "alpha": GATE_ALPHA, "passed": passed,
            "rule": "гейт направленный: набор обязан быть РАЗНООБРАЗНЕЕ случайного "
                    "(§С-A). Двусторонний вариант пустой — его прошёл бы icir-30, "
                    "чей вердикт на VAL «преимущество не обнаружено»"}
    fs33.write_atomic(STAGE_A / "gate.json",
                      json.dumps(gate, ensure_ascii=False, indent=1, default=float))
    print(f"[A] гейт: {'ПРОЙДЕН' if passed else 'НЕ ПРОЙДЕН'} — "
          f"{sel.PRIMARY_SELECTOR} K={sel.PRIMARY_K}: effective rank "
          f"{gate['effective_rank']:.3f} против случайного среднего "
          f"{gate['random_mean']:.3f} (p95 {gate['random_p95']:.3f}), "
          f"p_plus={gate['p_plus_eff_rank']:.3f}", flush=True)
    return passed


def run_theta_scan(ctx) -> None:
    """Чувствительность `greedy_decorr` к θ — структура на FIT, гейтом НЕ является.

    Нужна для выбора θ: замер 2026-08-25 показал, что θ=0.70 на этой библиотеке почти
    не связывает (p90 всех пар равен 0.526), и жадный набирает верхушку ICIR, которая
    сама по себе скоррелирована. θ выбирается по структуре на FIT и фиксируется ДО
    стадии B; выбирать его по результату на VAL нельзя.
    """
    fids, corr = sel.corr_fit(ctx)
    pos = {f: i for i, f in enumerate(fids)}
    quality = sel.read_quality()
    inp = sel.rankic_inputs(ctx)
    struct33 = pd.read_csv(fs33.STAGE_DIR["z0"] / "set_structure.csv")
    null = struct33[(struct33["rule"] == "random")
                    & (struct33["K"] == sel.PRIMARY_K)]["effective_rank"].to_numpy()

    rows = []
    for theta in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, 0.70):
        saved = sel.THETA0
        sel.THETA0 = theta
        try:
            path, esc = sel.greedy_decorr(fids, corr, quality, sel.PRIMARY_K)
        finally:
            sel.THETA0 = saved
        got = sel.set_structure(corr, pos, path)
        rows.append({"theta": theta, "K": sel.PRIMARY_K, **got,
                     "n_escalations": len(esc),
                     "theta_final": theta + sel.THETA_STEP * len(esc),
                     "p_plus_eff_rank": float((1 + int((null >= got["effective_rank"]).sum()))
                                              / (len(null) + 1)),
                     "fit_mean_rankic": _fit_rankic(inp, pos, path)})
    STAGE_A.mkdir(parents=True, exist_ok=True)
    fs33.write_atomic(STAGE_A / "theta_scan.csv", pd.DataFrame(rows).to_csv(index=False))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"),
          flush=True)


# ---------------------------------------------------------------------------
# стадия B: оценка на VAL
# ---------------------------------------------------------------------------

def run_b(ctx) -> None:
    import exp33_run as e33

    sets = load_sets()
    STAGE_B.mkdir(parents=True, exist_ok=True)
    rows, rankic = {}, {}
    path_m, path_r = STAGE_B / "metrics.csv", STAGE_B / "rankic_daily.csv"
    if path_m.is_file():
        rows = {r["atom_id"]: r for r in pd.read_csv(path_m).to_dict("records")}
    if path_r.is_file():
        daily = pd.read_csv(path_r, parse_dates=["begin"]).set_index("begin")
        rankic = {c: daily[c] for c in daily.columns}

    ledger = read_ledger()
    want = fingerprint(ctx.library_fingerprint)
    todo = [(sid, rec) for sid, rec in sets.items()
            if not (ledger.get((ARM, sid), {}).get("fp") == want
                    and f"{ARM}__{sid}" in rows and f"{ARM}__{sid}" in rankic)]
    print(f"[B] атомов всего {len(sets)}, к расчёту {len(todo)}", flush=True)

    for i, (sid, rec) in enumerate(todo, 1):
        aid = f"{ARM}__{sid}"
        t0 = time.time()
        row, series, _scores, _ = e33.evaluate_atom(ctx, ARM, rec["fids"])
        elapsed = time.time() - t0
        row.update({"atom_id": aid, "arm": ARM, "set_id": sid, "rule": rec["rule"],
                    "K": rec["K"], "seconds": round(elapsed, 2)})
        rows[aid], rankic[aid] = row, series
        ledger[(ARM, sid)] = {"arm": ARM, "set_id": sid, "status": "done",
                              "seconds": round(elapsed, 2), "fp": want}
        write_ledger(ledger)
        print(f"  {i}/{len(todo)} {sid}: mean_rankic {row['mean_rankic']:.6f} "
              f"({elapsed:.1f}с)", flush=True)

    fs33.write_atomic(path_m, pd.DataFrame([rows[k] for k in sorted(rows)]).to_csv(index=False))
    frame = pd.DataFrame({k: rankic[k] for k in sorted(rankic)})
    frame.index.name = "begin"
    fs33.write_atomic(path_r, frame.to_csv())


def verdict() -> dict:
    """Первичное сравнение §8 плюс описательные позиции остальных селекторов."""
    from factor_research import exp_stats

    daily = pd.read_csv(STAGE_B / "rankic_daily.csv", parse_dates=["begin"]).set_index("begin")
    null = null_rankic()
    if not daily.index.equals(null.index):
        raise SystemExit("бары стадии B не совпали с барами нуля exp33")
    t_null = null.mean(axis=0).to_numpy()
    null_mean = null.mean(axis=1)
    idx = exp_stats.block_index_matrix(len(null_mean), block=fs33.BOOT_BLOCK,
                                       n_boot=fs33.VAL_BOOT_N, seed=fs33.VAL_BOOT_SEED)

    def position(sid: str) -> dict:
        s = daily[f"{ARM}__{sid}"]
        t = float(s.mean())
        boot = exp_stats.block_bootstrap_mean((s - null_mean).to_numpy(), idx)
        p_plus = float((1 + int((t_null >= t).sum())) / (len(t_null) + 1))
        p_minus = float((1 + int((t_null <= t).sum())) / (len(t_null) + 1))
        return {"set_id": sid, "T": t, "p_plus": p_plus, "p_minus": p_minus,
                "mean_d": boot["mean"], "ci95_low": boot["ci95_low"],
                "ci95_high": boot["ci95_high"]}

    primary = position(sel.set_id(sel.PRIMARY_SELECTOR, sel.PRIMARY_K))
    if primary["p_plus"] <= 0.05 and primary["ci95_low"] > 0:
        outcome = "преимущество разнообразия обнаружено"
    elif primary["p_minus"] <= 0.05 and primary["ci95_high"] < 0:
        outcome = "разнообразие вредит"
    else:
        outcome = "преимущество не обнаружено"

    payload = {
        "comparison": f"{sel.set_id(sel.PRIMARY_SELECTOR, sel.PRIMARY_K)} против "
                      f"{len(t_null)} random_K30, арм equal_rank, VAL, средний дневной RankIC",
        "primary": primary, "outcome": outcome,
        "T_random_mean": float(t_null.mean()),
        "T_random_p95": float(np.quantile(t_null, 0.95)),
        "n_random": int(len(t_null)), "p_step": 1.0 / (len(t_null) + 1),
        "bootstrap": {"block": fs33.BOOT_BLOCK, "n_boot": fs33.VAL_BOOT_N,
                      "seed": fs33.VAL_BOOT_SEED, "n_days": int(len(null_mean))},
        "descriptive_K30": [position(sel.set_id(r, sel.PRIMARY_K))
                            for r in sel.SELECTOR_NAMES if r != sel.PRIMARY_SELECTOR],
        "note": "описательные позиции исходом не являются (§9): первичный селектор один, "
                "остальные три — иллюстрации",
    }
    fs33.write_atomic(STAGE_B / "verdict.json",
                      json.dumps(payload, ensure_ascii=False, indent=1, default=float))
    print(f"[B] первичный вердикт: {outcome} (p_plus={primary['p_plus']:.3f}, "
          f"CI=[{primary['ci95_low']:+.6f}, {primary['ci95_high']:+.6f}])", flush=True)
    return payload


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="стадии exp34")
    ap.add_argument("--stage", default="all", help="all | p0 | a | theta | b | report")
    args = ap.parse_args(argv)

    import exp33_run as e33

    meta = e33.bootstrap()
    from foundation.eval_protocol import EVAL_PROTOCOL

    print(f"exp34: панель {fs33.PANEL_DIR.name}, паспорт exp_22 {meta['_sha256'][:16]}, "
          f"ALPHA_PARTITION={__import__('os').environ.get('ALPHA_PARTITION', 'не задан')}",
          flush=True)
    print(f"  EVAL_PROTOCOL {EVAL_PROTOCOL.fingerprint()}", flush=True)
    ctx = e33.build_context()

    stages = ("p0", "a", "b", "report") if args.stage == "all" else (args.stage,)
    for name in stages:
        if name == "p0":
            if not run_p0(ctx):
                raise SystemExit("П-0 провален: переиспользовать нуль exp33 нельзя (§10)")
        elif name == "a":
            if not run_a(ctx) and args.stage == "all":
                print("[A] гейт не пройден: стадия B не запускается, VAL не просматривается "
                      "(§С-A). Это исход работы, а не сбой.", flush=True)
                return 0
        elif name == "theta":
            run_theta_scan(ctx)
        elif name == "b":
            run_b(ctx)
            verdict()
        elif name == "report":
            import exp34_report
            exp34_report.build()
        else:
            raise SystemExit(f"неизвестная стадия '{name}'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
