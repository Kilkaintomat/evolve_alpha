#!/usr/bin/env python
"""Чувствительность порогов допуска стадии 2: счёт по сохранённым отчётам.

Стадия 2 заново НЕ запускается и факторный код не исполняется. Каждый
`experiments/exp_NN/stage2_report.json` уже содержит покандидатные сырые
диагностики, а `pool.gate_regime_admit` — чистая функция от одной такой записи,
поэтому вся чувствительность считается пересчётом конъюнкции по сохранённым
числам.

Сохранённые булевы флаги (`ic_tstat_pass`, `fdr_pass`, `dsr_pass`, ...) здесь не
читаются вообще: они посчитаны при порогах своего прогона, и переиспользование
дало бы кривую одного и того же порога. Каждый гейт пересобирается из СЫРОЙ
величины, а BH-FDR — совместно по всей популяции через `pool.bh_fdr`.

Восемь осей вместо семи пресетных: `roll_pos_frac` внутри
`cross_span_ic_stability` (0.55) входит в жёсткую конъюнкцию при любом пресете,
но задан дефолтом сигнатуры и из CLI недоступен, поэтому меряется наравне с
остальными.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/stage2_threshold_sensitivity.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from factor_research import pool

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
OUT_DIR = EXPERIMENTS / "stage2_thresholds"

EXPS = (22, 23, 24, 25, 26, 27, 30)

# Пресеты `_PRESETS` из run_stage2.py плюс два порога, которых в них нет:
# full_span_year_frac живёт дефолтом argparse (0.6 при любом пресете), а
# stab9y_roll — дефолтом сигнатуры cross_span_ic_stability (0.55, вне CLI).
PRESETS: dict[str, dict[str, float]] = {
    "research_relaxed": {"tstat": 2.0, "fdr_q": 0.10, "roll_v1": 0.55,
                         "autocorr": 0.7, "dsr": 0.5, "adf": 0.25},
    "paper_strict":     {"tstat": pool.HLZ_TSTAT, "fdr_q": float("nan"), "roll_v1": 0.55,
                         "autocorr": 0.8, "dsr": 0.95, "adf": 0.5},
    "ensemble":         {"tstat": 2.0, "fdr_q": 0.25, "roll_v1": 0.55,
                         "autocorr": 0.7, "dsr": 0.1, "adf": 0.25},
    "strong":           {"tstat": 2.0, "fdr_q": 0.15, "roll_v1": 0.6,
                         "autocorr": 0.7, "dsr": 0.1, "adf": 0.25},
}
STAB9Y_YEAR_DEFAULT = 0.6    # --full-span-year-frac, одинаков во всех пресетах
STAB9Y_ROLL_FIXED = 0.55     # pool.cross_span_ic_stability(roll_pos_frac=...), вне CLI

# Гейты, стоящие в конъюнкции при любом пресете (П-6: leak и stab9y безусловны).
BASE_GATES = ("leak", "tstat", "roll_v1", "stab9y_year", "stab9y_roll")
FDR_PRESETS = ("research_relaxed", "ensemble", "strong")
STRONG_EXTRA = ("hlz", "autocorr", "sign")


# ---------------------------------------------------------------------------
# Популяция
# ---------------------------------------------------------------------------

def _col(rows: list[dict], key: str) -> np.ndarray:
    """Столбец сырой величины; отсутствующее и None становятся NaN (fail-closed)."""
    return np.array([r.get(key, np.nan) if r.get(key) is not None else np.nan
                     for r in rows], dtype=float)


def load_population(exp: int, *, variant: str = "full") -> dict:
    """Сырые диагностики одной популяции плюс пороги её собственного прогона.

    variant="fit" читает stage2_report_strong.json: у пресета strong доля лет
    stab9y считается только по годам обучения, и это ДРУГОЕ число, чем
    сохранённое в каноническом отчёте. Такой отчёт есть только у exp_22.
    """
    stem = "stage2_report_strong" if variant == "fit" else "stage2_report"
    rep = json.loads((EXPERIMENTS / f"exp_{exp}" / f"{stem}.json").read_text())
    fids = sorted(rep["factors"])
    rows = [rep["factors"][f] for f in fids]
    par = rep["params"]
    return {
        "exp": exp, "variant": variant,
        "fid": np.array(fids, dtype=object),
        # П-6: допуск по МОДУЛЮ t, знак кандидата решения не меняет
        "t": np.abs(_col(rows, "ic_tstat_nw")),
        "pval": _col(rows, "ic_pval_nw"),
        "roll_v1": _col(rows, "ic_roll_pos_frac"),
        "y9": _col(rows, "ic_year_sign_frac_full"),
        "roll9": _col(rows, "ic_roll_pos_frac_full"),
        "autocorr": _col(rows, "rank_autocorr"),
        "dsr": _col(rows, "deflated_sharpe"),
        "adf": _col(rows, "adf_frac_pass_factor"),
        "adf_p": _col(rows, "adf_median_p_factor"),
        "leak": np.array([bool(r.get("leak_ok", False)) for r in rows]),
        "sign": np.array([bool(r.get("sign_agreement_pass", False)) for r in rows]),
        "gates": rep["gates"],
        "n_programs": int(par["n_trials_dsr"]),
        "n_clusters": int(rep.get("n_corr_clusters", 0)),
        "pool_pbo": float(rep.get("pool_pbo", float("nan"))),
        "saved_admitted": set(rep["hard_admitted"]),
        # Пороги ЭТОГО прогона: exp_22..27 считались с --tstat-gate 1.0, что не
        # является значением ни одного пресета.
        "base": {"tstat": float(par["tstat_gate"]),
                 "fdr_q": float(par["fdr_q"]),
                 "roll_v1": float(par.get("stability_roll_frac", 0.55)),
                 "stab9y_year": float(par["full_span_year_frac"]),
                 "stab9y_roll": STAB9Y_ROLL_FIXED,
                 "autocorr": float(par["autocorr_gate"]),
                 "dsr": float(par["dsr_gate"]),
                 "adf": float(par["adf_pass_frac"]),
                 "fdr_m": int(par["n_trials_dsr"])},
    }


def preset_thresholds(preset: str, *, fdr_m: int) -> dict:
    """Вектор порогов пресета дословно, включая два внепресетных."""
    return dict(PRESETS[preset], stab9y_year=STAB9Y_YEAR_DEFAULT,
                stab9y_roll=STAB9Y_ROLL_FIXED, fdr_m=fdr_m)


# ---------------------------------------------------------------------------
# Ядро: покандидатные булевы по каждому активному гейту
# ---------------------------------------------------------------------------

def _fdr_mask(pop: dict, q: float, m: int) -> np.ndarray:
    """Совместный BH по всей популяции: пересчитывается, а не берётся из отчёта."""
    pv = {fid: float(p) for fid, p in zip(pop["fid"], pop["pval"]) if np.isfinite(p)}
    keep = pool.bh_fdr(pv, q=q, m=m)
    return np.array([fid in keep for fid in pop["fid"]])


def gate_flags(pop: dict, th: dict, *, gates: str) -> pd.DataFrame:
    """Булев столбец на каждый гейт, участвующий в конъюнкции режима `gates`.

    Сравнение с NaN даёт False, то есть fail-closed — ровно тот контракт, по
    которому cross_span_ic_stability возвращает pass=False на пустом ряде.
    """
    cols = {
        "leak": pop["leak"],
        "tstat": pop["t"] >= th["tstat"],
        "roll_v1": pop["roll_v1"] >= th["roll_v1"],
        "stab9y_year": pop["y9"] >= th["stab9y_year"],
        "stab9y_roll": pop["roll9"] >= th["stab9y_roll"],
    }
    if gates in FDR_PRESETS:
        cols["fdr"] = _fdr_mask(pop, th["fdr_q"], th["fdr_m"])
    if gates == "strong":
        cols["hlz"] = pop["t"] >= pool.HLZ_TSTAT
        cols["autocorr"] = pop["autocorr"] >= th["autocorr"]
        cols["sign"] = pop["sign"]
    return pd.DataFrame(cols, index=pop["fid"])


def n_admitted(pop: dict, th: dict, *, gates: str) -> int:
    """Число допущенных при векторе порогов th в режиме gates."""
    return int(gate_flags(pop, th, gates=gates).all(axis=1).sum())


# ---------------------------------------------------------------------------
# Шаг 1: базы и сверка воспроизводимости
# ---------------------------------------------------------------------------

def baseline_table(pops: list[dict]) -> pd.DataFrame:
    """Две базы отсчёта (В1) плюс гейт корректности всего инструмента.

    База `params` — пороги, записанные в самом отчёте: она обязана воспроизвести
    сохранённый `hard_admitted` точно, иначе пересчёт неверен и остальные
    таблицы смысла не имеют. База `ensemble` — пресет дословно, единая шкала
    для семи популяций.
    """
    out = []
    for pop in pops:
        own = dict(pop["base"])
        flags = gate_flags(pop, own, gates=pop["gates"])
        got = set(pop["fid"][flags.all(axis=1).values])
        saved = pop["saved_admitted"]
        ens = preset_thresholds("ensemble", fdr_m=pop["n_programs"])
        out.append({
            "exp": pop["exp"], "variant": pop["variant"],
            "n_candidates": len(pop["fid"]),
            "gates_run": pop["gates"], "n_programs": pop["n_programs"],
            "base_params_tstat": own["tstat"], "base_params_fdr_q": own["fdr_q"],
            "admitted_params": len(got),
            "admitted_ensemble": n_admitted(pop, ens, gates="ensemble"),
            "saved_hard_admitted": len(saved),
            "reproduced": len(got ^ saved) == 0,
            "only_saved": len(saved - got), "only_recomputed": len(got - saved),
        })
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Шаг 2: кто связывает
# ---------------------------------------------------------------------------

ADF_ALPHA = 0.05      # --adf-alpha, одинаков во всех пресетах

# Величины, которые считаются и печатаются, но в конъюнкцию базовых пресетов не
# входят (П-9 вывела DSR/автокорреляцию/ADF в диагностику; hlz/autocorr/sign
# возвращаются в конъюнкцию только у пресета strong).
DIAGNOSTIC_GATES = ("hlz", "autocorr", "sign", "dsr", "adf")

_GATE_THRESHOLD_KEY = {"tstat": "tstat", "roll_v1": "roll_v1",
                       "stab9y_year": "stab9y_year", "stab9y_roll": "stab9y_roll",
                       "fdr": "fdr_q", "autocorr": "autocorr", "dsr": "dsr",
                       "adf": "adf"}


def diagnostic_flags(pop: dict, th: dict) -> pd.DataFrame:
    """Булевы диагностических величин при тех же порогах, что печатает отчёт."""
    return pd.DataFrame({
        "hlz": pop["t"] >= pool.HLZ_TSTAT,
        "autocorr": pop["autocorr"] >= th["autocorr"],
        "sign": pop["sign"],
        "dsr": pop["dsr"] >= th["dsr"],
        # adf_pass в pool.factor_gate_report это И двух условий, а не одного
        "adf": (pop["adf_p"] < ADF_ALPHA) & (pop["adf"] >= th["adf"]),
    }, index=pop["fid"])


def _attribution_rows(pop: dict, th: dict, *, gates: str, tag: dict) -> list[dict]:
    """Строки атрибуции для одного вектора порогов в одном режиме."""
    flags = gate_flags(pop, th, gates=gates)
    admitted = flags.all(axis=1)
    head = tag | {"exp": pop["exp"], "n_candidates": len(pop["fid"]),
                  "n_admitted": int(admitted.sum())}
    rows = []
    for gate in flags.columns:
        others = flags.drop(columns=gate).all(axis=1)
        rows.append(head | {
            "gate": gate, "in_conjunction": True,
            "threshold": th.get(_GATE_THRESHOLD_KEY.get(gate, ""), np.nan),
            "n_fail": int((~flags[gate]).sum()),
            "n_added_if_dropped": int((~flags[gate] & others).sum()),
            "n_removed_if_added": np.nan})
    diag = diagnostic_flags(pop, th)
    for gate in DIAGNOSTIC_GATES:
        if gate in flags.columns:
            continue
        rows.append(head | {
            "gate": gate, "in_conjunction": False,
            "threshold": th.get(_GATE_THRESHOLD_KEY.get(gate, ""), np.nan),
            "n_fail": int((~diag[gate]).sum()),
            "n_added_if_dropped": np.nan,
            "n_removed_if_added": int((admitted & ~diag[gate]).sum())})
    return rows


def attribution_table(pops: list[dict]) -> pd.DataFrame:
    """Сколько кандидатов отсекает каждый гейт и сколько отсекает ЭКСКЛЮЗИВНО.

    Для гейта В конъюнкции эксклюзивный вклад это `n_added_if_dropped` — сколько
    кандидатов допустилось бы, если снять именно его. Для диагностической
    величины считается зеркальная цифра `n_removed_if_added`: сколько уже
    допущенных ушло бы, если вернуть её в конъюнкцию при её же пороге. Гейт с
    нулём в своей колонке декоративен.
    """
    rows = []
    for pop in pops:
        for name, th in (("params", dict(pop["base"])),
                         ("ensemble", preset_thresholds("ensemble",
                                                        fdr_m=pop["n_programs"]))):
            rows += _attribution_rows(pop, th, gates=pop["gates"], tag={"base": name})
    return pd.DataFrame(rows)



# ---------------------------------------------------------------------------
# Шаг 3: кривые допуска
# ---------------------------------------------------------------------------

def _grid(lo: float, hi: float, step: float) -> np.ndarray:
    return np.round(np.arange(lo, hi + step / 2, step), 4)


# Сетка гуще там, где гейт реально связывает, и крупными узлами там, где он
# декоративен. Ось hlz отдельной не заводится: это та же величина |t_NW| при
# фиксированной константе 3.0, её накрывает ось tstat.
AXIS_GRID: dict[str, np.ndarray] = {
    "tstat": _grid(0.0, 5.0, 0.1),
    "fdr_q": np.array([0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.075, 0.10,
                       0.125, 0.15, 0.20, 0.25, 0.30, 0.40, 0.60, 0.80, 1.0]),
    "roll_v1": _grid(0.40, 0.85, 0.025),
    "stab9y_year": _grid(0.0, 1.0, 0.025),
    "stab9y_roll": _grid(0.35, 0.80, 0.025),
    "autocorr": _grid(-0.10, 1.0, 0.025),
    "dsr": np.array([0.0, 1e-4, 1e-3, 0.01, 0.02, 0.05, 0.10, 0.25, 0.50, 0.75, 0.95, 0.99]),
    "adf": _grid(0.0, 1.0, 0.05),
}
# Оси, стоящие в конъюнкции базовых пресетов, двигаются на месте; остальные
# кривые отвечают на другой вопрос — сколько осталось бы, если ВЕРНУТЬ гейт в
# конъюнкцию при пороге v (на базе он не стоит вовсе).
IN_CONJUNCTION_AXES = ("tstat", "fdr_q", "roll_v1", "stab9y_year", "stab9y_roll")


def _armed_mask(pop: dict, axis: str, value: float) -> np.ndarray:
    """Булев диагностической величины при пороге value."""
    if axis == "autocorr":
        return pop["autocorr"] >= value
    if axis == "dsr":
        return pop["dsr"] >= value
    return (pop["adf_p"] < ADF_ALPHA) & (pop["adf"] >= value)


def curve_table(pops: list[dict]) -> pd.DataFrame:
    """Число допущенных как функция одного порога при остальных на базе."""
    out = []
    for pop in pops:
        bases = (("params", dict(pop["base"])),
                 ("ensemble", preset_thresholds("ensemble", fdr_m=pop["n_programs"])))
        for base_name, base_th in bases:
            base_flags = gate_flags(pop, base_th, gates=pop["gates"])
            for axis, grid in AXIS_GRID.items():
                for value in grid:
                    if axis in IN_CONJUNCTION_AXES:
                        th = dict(base_th)
                        th[axis if axis != "fdr_q" else "fdr_q"] = float(value)
                        n = n_admitted(pop, th, gates=pop["gates"])
                        mode = "in_conjunction"
                    else:
                        n = int((base_flags.all(axis=1).values
                                 & _armed_mask(pop, axis, float(value))).sum())
                        mode = "if_armed"
                    out.append({"exp": pop["exp"], "base": base_name, "axis": axis,
                                "mode": mode, "value": float(value), "n_admitted": n})
    return pd.DataFrame(out)


def fdr_m_table(pops: list[dict]) -> pd.DataFrame:
    """Срез по множественности: q против того, что подставлено в m (П-9).

    m по числу поданных p-значений — прежнее поведение bh_fdr без аргумента;
    m по числу корреляционных кластеров — величина, которую П-9 отвергла как
    заниженную; m по числу испробованных программ — действующее правило.
    """
    out = []
    for pop in pops:
        m_options = {"submitted": int(np.isfinite(pop["pval"]).sum()),
                     "clusters": pop["n_clusters"],
                     "programs": pop["n_programs"]}
        base_th = preset_thresholds("ensemble", fdr_m=pop["n_programs"])
        for m_name, m in m_options.items():
            for q in AXIS_GRID["fdr_q"]:
                th = dict(base_th, fdr_q=float(q), fdr_m=m)
                out.append({"exp": pop["exp"], "m_source": m_name, "m": m,
                            "fdr_q": float(q),
                            "n_admitted": n_admitted(pop, th, gates=pop["gates"])})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Шаг 4: четыре пресета в общих координатах
# ---------------------------------------------------------------------------

def _preset_populations(pops: list[dict], preset: str) -> list[tuple[dict, str]]:
    """Популяции, на которых пресет считается, и отметка о промежутке stab9y.

    У strong доля лет stab9y считается ТОЛЬКО по годам обучения, а канонические
    отчёты хранят её по полному промежутку fit+V1. Точная величина есть лишь у
    exp_22 (stage2_report_strong.json); на остальных шести strong считается по
    полному промежутку и это ВЕРХНЯЯ граница допуска: годы V1 совпадают со своим
    же якорем почти автоматически.
    """
    if preset != "strong":
        return [(pop, "full") for pop in pops]
    out = [(pop, "full") for pop in pops]
    out.append((load_population(22, variant="fit"), "fit"))
    return out


def preset_tables(pops: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Сколько допускает каждый пресет на каждой популяции и чем они различаются.

    paper_strict показан двумя колонками: покандидатной конъюнкцией и тем, что
    скрипт выдаёт на самом деле — оптовое правило обнуляет допуск целиком, если
    пуловый PBO не конечен или не ниже 0.5.
    """
    counts, attribution = [], []
    for preset in PRESETS:
        for pop, span in _preset_populations(pops, preset):
            th = preset_thresholds(preset, fdr_m=pop["n_programs"])
            n = n_admitted(pop, th, gates=preset)
            pbo = pop["pool_pbo"]
            pbo_pass = bool(np.isfinite(pbo) and pbo < 0.5)
            counts.append({
                "exp": pop["exp"], "preset": preset, "stab9y_span": span,
                "n_candidates": len(pop["fid"]), "n_admitted": n,
                "pool_pbo": pbo, "pool_pbo_pass": pbo_pass,
                "n_admitted_as_coded": (n if preset != "paper_strict"
                                        else (n if pbo_pass else 0))})
            attribution += _attribution_rows(pop, th, gates=preset,
                                             tag={"preset": preset, "stab9y_span": span})
    return pd.DataFrame(counts), pd.DataFrame(attribution)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="чувствительность порогов допуска стадии 2")
    ap.parse_args(argv)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    pops = [load_population(e) for e in EXPS]
    # Восьмая строка сверки: пресет strong на своей собственной популяции
    # (fit-промежуток stab9y), единственный отчёт другого режима в дереве.
    base = baseline_table(pops + [load_population(22, variant="fit")])
    base.to_csv(OUT_DIR / "baseline.csv", index=False)
    print(base.to_string(index=False))
    if not base["reproduced"].all():
        raise SystemExit("пересчёт не воспроизводит сохранённый hard_admitted — "
                         "остальные таблицы считать нельзя")
    print(f"\nвоспроизведение точное на {len(base)} популяциях")

    attr = attribution_table(pops)
    attr.to_csv(OUT_DIR / "attribution.csv", index=False)
    print("\n== эксклюзивный вклад гейтов, база ensemble ==")
    piv = (attr[attr["base"] == "ensemble"]
           .pivot(index="gate", columns="exp",
                  values="n_added_if_dropped")
           .fillna(attr[attr["base"] == "ensemble"]
                   .pivot(index="gate", columns="exp", values="n_removed_if_added")))
    print(piv.to_string())
    curves = curve_table(pops)
    curves.to_csv(OUT_DIR / "curves.csv", index=False)
    fdr_m = fdr_m_table(pops)
    fdr_m.to_csv(OUT_DIR / "fdr_m_slice.csv", index=False)
    print("\n== кривая допуска на exp_22, база ensemble (крупные узлы) ==")
    c22 = curves[(curves["exp"] == 22) & (curves["base"] == "ensemble")]
    for axis in AXIS_GRID:
        sub = c22[c22["axis"] == axis]
        step = max(1, len(sub) // 8)
        pairs = " ".join(f"{v:g}:{n}" for v, n in
                         zip(sub["value"].values[::step], sub["n_admitted"].values[::step]))
        print(f"  {axis:12s} [{sub['mode'].iloc[0]:15s}] {pairs}")
    presets, preset_attr = preset_tables(pops)
    presets.to_csv(OUT_DIR / "presets.csv", index=False)
    preset_attr.to_csv(OUT_DIR / "preset_attribution.csv", index=False)
    print("\n== пресеты на одной шкале: допущено ==")
    print(presets.pivot(index=["preset", "stab9y_span"], columns="exp",
                        values="n_admitted").to_string())
    print("\npaper_strict как написано в коде (оптовое правило PBO):")
    ps = presets[presets["preset"] == "paper_strict"]
    print(ps[["exp", "n_admitted", "pool_pbo", "pool_pbo_pass",
              "n_admitted_as_coded"]].to_string(index=False))
    print(f"\nwrote {OUT_DIR}: baseline, attribution, curves, fdr_m_slice, "
          f"presets, preset_attribution")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
