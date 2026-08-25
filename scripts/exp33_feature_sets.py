#!/usr/bin/env python
"""exp33: замороженные манифесты — арм-конфигурации, наборы фич и sidecar-хеши.

Три манифеста предрегистрации `docs/protocol/exp33_feature_pruning.md`, каждый с
отдельным файлом `.sha256` рядом (хеш не хранится внутри хешируемого файла):

  --manifest arms        arms.json, полный набор параметров десяти армов (§6) плюс
                         параметры книги; создаётся ПЕРВЫМ, до З-0, потому что
                         З-0 считает Sharpe и Calmar одиночной книги и обязан взять
                         её параметры из замороженного файла, а не из литералов;
  --manifest primary     feature_sets_primary.json, 700 урезанных наборов и
                         full_K347 (§9); требует factor_stats.csv из З-0;
  --manifest importance  feature_sets_importance.json, семь наборов по
                         PredictionValuesChange полной FIT-модели yetirank (§9);
                         требует принятой З-1.

Модуль сознательно не грузит панель и не трогает окружение: он читает каталог
факторов, `factor_stats.csv` и пикл модели. Драйвер `exp33_run.py` импортирует
отсюда пути, замороженные константы и правила построения наборов.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp33_feature_sets.py --manifest arms
    PYTHONPATH=src .venv/bin/python scripts/exp33_feature_sets.py --manifest primary
    PYTHONPATH=src .venv/bin/python scripts/exp33_feature_sets.py --manifest importance
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

# --- входы (§5) --------------------------------------------------------------------
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
LIB_DIR = ROOT / "experiments" / "exp_22" / "selected"
RUN_META = ROOT / "experiments" / "exp_22" / "run_meta.json"
PROTOCOL = ROOT / "docs" / "protocol" / "exp33_feature_pruning.md"
ARCHIVE = ROOT / "experiments" / "holdout26_combiners" / "b2_k3n2"
ARCHIVE_SIGNS = ROOT / "experiments" / "exp_22" / "backtest" / "signs_fit.json"
WIDES_SRC = ROOT / "experiments" / "holdout26_combiners" / "wides" / "exp_22"

# --- выход (§19) -------------------------------------------------------------------
OUT = ROOT / "experiments" / "exp33_feature_pruning"
WIDES = OUT / "wides"
STAGE_DIR = {"z0": OUT / "z0_preflight", "z1": OUT / "z1_control",
             "z2": OUT / "z2_primary", "z3": OUT / "z3_grid",
             "z4": OUT / "z4_null_learned", "z5": OUT / "z5_importance"}
LEDGER = OUT / "ledger.jsonl"

# --- окна и книга ------------------------------------------------------------------
FIT_START, FIT_END = "2014-01-01", "2022-12-31"
VAL_START, VAL_END = "2023-01-01", "2024-12-31"
TOP_K, N_DROP = 3, 2

# --- наборы (§8, §9) ---------------------------------------------------------------
K_FULL = 347
K_LEVELS = (260, 173, 100, 50, 30, 15, 5)
PRIMARY_K = 30
CURVE_SEEDS = 30       # seeds 0..29 на каждый из семи K
PRIMARY_SEEDS = 499    # seeds 0..498 на K=30
PAIRED_K = (173, 50, 15)
PAIRED_SEEDS = 10      # seeds 0..9 у обучаемых армов (З-4) и у контрастов §14
SELECTORS = ("icir", "sharpe", "calmar")

# --- модели (§5, §6) ---------------------------------------------------------------
MODEL_SEED = 0
RECENCY_HALFLIFE = 252
THREADS = 1
FEATURE_NORM = "zscore"

# Замороженные конфигурации десяти армов. Ключ `params` уходит в `Combiner(params=...)`
# КАК ЕСТЬ, поэтому здесь нет полей, которые Combiner проставляет сам и на которые
# упадёт с дублирующимся аргументом: `fit_intercept=False` у линейных и `max_iter=2000`
# у ElasticNet зашиты в combiner.py и продублированы ниже только в `frozen_note`.
ARMS: dict[str, dict] = {
    "equal_rank": {
        "kind": "no_fit", "params": {}, "influence": "sign_over_k",
        "frozen_note": "внутрибарный pct-rank, центрирование, модули 1/K, знак sign(ICIR) на FIT",
    },
    "ic_blend": {
        "kind": "combiner", "params": {}, "influence": "icir",
        "frozen_note": "статические веса ICIR на FIT, не ic_blend_rolling",
    },
    "ridge": {
        "kind": "combiner", "params": {"alpha": 1.0, "random_state": 0}, "influence": "coef",
        "frozen_note": "fit_intercept=False (combiner.py), StandardScaler",
    },
    "elasticnet": {
        "kind": "combiner",
        "params": {"alpha": 1e-3, "l1_ratio": 0.5, "random_state": 0}, "influence": "coef",
        "frozen_note": "max_iter=2000 и fit_intercept=False (combiner.py), StandardScaler",
    },
    "lightgbm": {
        "kind": "combiner",
        "params": {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 100,
                   "reg_alpha": 1.0, "reg_lambda": 5.0, "min_child_samples": 30,
                   "subsample": 0.8, "colsample_bytree": 0.8},
        "influence": "gain",
        "frozen_note": "regression; deterministic/force_row_wise/num_threads=1 из seed",
    },
    "lambdarank": {
        "kind": "combiner",
        "params": {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100,
                   "reg_alpha": 1.0, "reg_lambda": 5.0, "min_child_samples": 30},
        "influence": "gain",
        "frozen_note": "relevance 5 градаций; sample weights не принимает",
    },
    "xgboost": {
        "kind": "combiner",
        "params": {"max_depth": 3, "learning_rate": 0.05, "n_estimators": 200,
                   "reg_alpha": 1.0, "reg_lambda": 5.0, "min_child_weight": 30,
                   "subsample": 0.8, "colsample_bytree": 0.8,
                   "n_jobs": 1, "random_state": 0},
        "influence": "gain", "frozen_note": "regression",
    },
    "logreg": {
        "kind": "combiner", "params": {"C": 1.0, "max_iter": 1000}, "influence": "coef",
        "frozen_note": "знак таргета; L2, lbfgs, fit_intercept=False (combiner.py), StandardScaler",
    },
    "yetirank": {
        "kind": "combiner",
        "params": {"n_estimators": 100, "learning_rate": 0.05, "depth": 4,
                   "l2_leaf_reg": 5.0, "min_child_samples": 30},
        "influence": "pvc",
        "frozen_note": "YetiRank; thread_count=1 (combiner.py); sample weights не принимает",
    },
    "catboost": {
        "kind": "combiner",
        "params": {"n_estimators": 100, "learning_rate": 0.05, "depth": 4,
                   "l2_leaf_reg": 5.0, "min_child_samples": 30},
        "influence": "pvc", "frozen_note": "RMSE; тот же budget/depth/regularization, что у yetirank",
    },
}
ARM_NAMES = tuple(ARMS)
LEARNED_ARMS = tuple(a for a in ARM_NAMES if a != "equal_rank")

# Оценки полного прогона до З-1 (§10, колонка «full, с»). После З-1 их заменяет
# измеренный timing.json.
FULL_SECONDS = {"equal_rank": 11.0, "ic_blend": 15.0, "ridge": 20.0, "elasticnet": 40.0,
                "logreg": 30.0, "lightgbm": 90.0, "lambdarank": 120.0,
                "catboost": 120.0, "xgboost": 150.0, "yetirank": 200.0}

# Архивные reference-значения net PnL книги B2 k3n2 на VAL (приёмка З-1, п.1-3).
ARCHIVE_ARM = {"equal_rank": "equal_rank_fit", "ic_blend": "ic_blend", "lightgbm": "lightgbm"}
ARCHIVE_NET_PNL = {"equal_rank": 0.8712139903778735,
                   "ic_blend": 0.7216024864599004,
                   "lightgbm": 0.6535074629071169}

# --- бутстрап (§7.1, §12) ----------------------------------------------------------
BOOT_BLOCK = 20
VAL_BOOT_N = 10_000
VAL_BOOT_SEED = 33001
FIT_BOOT_N = 1_000
FIT_BOOT_SEED = 33000
BORDERLINE_LO, BORDERLINE_HI = 0.05, 0.95


# ---------------------------------------------------------------------------
# хеши и запись
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def write_atomic(path: Path, text: str) -> None:
    """Запись через временный файл и os.replace (§20)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def write_manifest(path: Path, payload: dict, *, indent: int | None) -> str:
    """Записать манифест и sidecar `.sha256`; вернуть хеш."""
    write_atomic(path, json.dumps(payload, ensure_ascii=False, indent=indent))
    digest = sha256_file(path)
    write_atomic(path.with_suffix(path.suffix + ".sha256"), digest + "\n")
    return digest


def read_sha(path: Path) -> str | None:
    side = path.with_suffix(path.suffix + ".sha256")
    return side.read_text().strip() if side.is_file() else None


# ---------------------------------------------------------------------------
# библиотека
# ---------------------------------------------------------------------------

def library_fids() -> list[str]:
    """Отсортированный список fid библиотеки base (347 факторов exp_22)."""
    fids = sorted(d.name for d in LIB_DIR.iterdir()
                  if d.is_dir() and (d / "factor.py").is_file())
    if len(fids) != K_FULL:
        raise SystemExit(f"библиотека {LIB_DIR}: {len(fids)} факторов вместо {K_FULL}")
    return fids


def library_fingerprint(fids: list[str]) -> str:
    """sha256 по отсортированным парам `fid:sha256(factor.py)` (§5: 7b086744…)."""
    h = hashlib.sha256()
    for fid in fids:
        h.update(f"{fid}:{sha256_file(LIB_DIR / fid / 'factor.py')}".encode())
    return h.hexdigest()


# ---------------------------------------------------------------------------
# правила построения наборов (§9, §7)
# ---------------------------------------------------------------------------

def permutation(seed: int, n: int) -> list[int]:
    """Перестановка ПОЗИЦИЙ отсортированного списка fid через PCG64.

    Переставляются позиции, а не массив строк: результат не зависит от dtype.
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    return [int(i) for i in rng.permutation(n)]


def random_set(fids: list[str], perm: list[int], k: int) -> list[str]:
    """`random-K` — первые K элементов сохранённой перестановки (§15)."""
    return [fids[i] for i in perm[:k]]


def selected_set(order: list[str], k: int) -> list[str]:
    """Top-K из готового порядка селектора."""
    return list(order[:k])


def selector_order(stats: dict[str, dict], rule: str) -> list[str]:
    """Порядок факторов селектором: убывание критерия, тай-брейк по fid (§7, A5).

    `icir` — по abs(mean(RankIC)/sd(RankIC)); `sharpe` и `calmar` — по метрике
    одиночной B2-книги на FIT (фактор подан со знаком FIT).
    """
    key = {"icir": "abs_icir", "sharpe": "sharpe_b2", "calmar": "calmar_b2",
           "importance": "importance"}[rule]
    return sorted(stats, key=lambda fid: (-float(stats[fid][key]), fid))


def set_id(rule: str, k: int, seed: int | None = None) -> str:
    if rule == "full":
        return f"full_K{k}"
    if rule == "random":
        return f"random_K{k}_s{seed:03d}"
    return f"{rule}_K{k}"


def _record(sid: str, rule: str, k: int, seed: int | None, fids: list[str]) -> dict:
    return {"set_id": sid, "rule": rule, "K": k, "seed": seed,
            "parent_permutation_seed": seed if rule == "random" else None,
            "fids": fids}


def primary_sets(fids: list[str], stats: dict[str, dict]) -> tuple[list[dict], dict[str, list[int]]]:
    """700 урезанных наборов плюс full_K347, и перестановки, из которых они выросли."""
    perms = {seed: permutation(seed, len(fids)) for seed in range(PRIMARY_SEEDS)}
    records = [_record(set_id("full", K_FULL), "full", K_FULL, None, list(fids))]
    for k in K_LEVELS:                                   # кривые: seeds 0..29 x семь K
        for seed in range(CURVE_SEEDS):
            records.append(_record(set_id("random", k, seed), "random", k, seed,
                                   random_set(fids, perms[seed], k)))
    for seed in range(CURVE_SEEDS, PRIMARY_SEEDS):       # первичный K=30: seeds 30..498
        records.append(_record(set_id("random", PRIMARY_K, seed), "random", PRIMARY_K, seed,
                               random_set(fids, perms[seed], PRIMARY_K)))
    for rule in SELECTORS:
        order = selector_order(stats, rule)
        for k in K_LEVELS:
            records.append(_record(set_id(rule, k), rule, k, None, selected_set(order, k)))
    return records, {str(s): p for s, p in perms.items()}


def importance_sets(order: list[str]) -> list[dict]:
    return [_record(set_id("importance", k), "importance", k, None, selected_set(order, k))
            for k in K_LEVELS]


# ---------------------------------------------------------------------------
# манифесты
# ---------------------------------------------------------------------------

def build_arms() -> dict:
    return {
        "protocol": "exp33_feature_pruning",
        "model_seed": MODEL_SEED,
        "recency_halflife": RECENCY_HALFLIFE,
        "threads": THREADS,
        "feature_norm": FEATURE_NORM,
        "book": {"name": "B2", "top_k": TOP_K, "n_drop": N_DROP, "fee_bps": 3.0,
                 "window": [VAL_START, VAL_END]},
        "fit_window": [FIT_START, FIT_END],
        "arms": ARMS,
    }


def read_factor_stats() -> dict[str, dict]:
    """factor_stats.csv из З-0 в словарь fid -> строка."""
    import pandas as pd

    path = STAGE_DIR["z0"] / "factor_stats.csv"
    if not path.is_file():
        raise SystemExit(f"нет {path}: сначала посчитай З-0 "
                         f"(scripts/exp33_run.py --stage z0)")
    df = pd.read_csv(path).set_index("fid")
    return {fid: row for fid, row in df.to_dict("index").items()}


def _importance_vector() -> dict[str, float]:
    """PredictionValuesChange полной FIT-модели yetirank из З-1."""
    import pickle

    import exp33_internals as internals

    model_path = STAGE_DIR["z1"] / "models" / f"yetirank__{set_id('full', K_FULL)}.pkl"
    if not model_path.is_file():
        raise SystemExit(f"нет {model_path}: сначала пройди З-1")
    cmb = pickle.loads(model_path.read_bytes())
    fids = json.loads((STAGE_DIR["z1"] / "influence" /
                       f"yetirank__{set_id('full', K_FULL)}.json").read_text())["fids"]
    return dict(zip(fids, internals.native_influence("yetirank", cmb, fids)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="манифесты exp33 и их sidecar-хеши")
    ap.add_argument("--manifest", required=True, choices=("arms", "primary", "importance"))
    args = ap.parse_args(argv)

    OUT.mkdir(parents=True, exist_ok=True)
    if args.manifest == "arms":
        path = OUT / "arms.json"
        digest = write_manifest(path, build_arms(), indent=1)
        print(f"arms.json: {len(ARMS)} армов, sha256 {digest[:16]}")
        return 0

    fids = library_fids()
    fingerprint = library_fingerprint(fids)

    if args.manifest == "primary":
        records, perms = primary_sets(fids, read_factor_stats())
        payload = {
            "protocol": "exp33_feature_pruning",
            "library_fingerprint": fingerprint,
            "n_factors": len(fids),
            "fids_sorted": fids,
            "k_levels": list(K_LEVELS), "k_full": K_FULL,
            "curve_seeds": CURVE_SEEDS, "primary_seeds": PRIMARY_SEEDS,
            "rng": "numpy.random.Generator(PCG64(seed)).permutation(347), первые K позиций",
            "permutations": perms,
            "sets": records,
        }
        digest = write_manifest(OUT / "feature_sets_primary.json", payload, indent=None)
        n_random = sum(1 for r in records if r["rule"] == "random")
        n_sel = sum(1 for r in records if r["rule"] in SELECTORS)
        print(f"feature_sets_primary.json: {len(records)} наборов "
              f"({n_random} random + {n_sel} отобранных + full), sha256 {digest[:16]}")
        return 0

    weights = _importance_vector()
    order = selector_order({fid: {"importance": v} for fid, v in weights.items()}, "importance")
    payload = {
        "protocol": "exp33_feature_pruning",
        "library_fingerprint": fingerprint,
        "arms_sha256": read_sha(OUT / "arms.json"),
        "primary_sets_sha256": read_sha(OUT / "feature_sets_primary.json"),
        "fit_dates_sha256": json.loads(
            (STAGE_DIR["z0"] / "reliability.json").read_text())["fit_dates_sha256"],
        "model": "yetirank",
        "model_sha256": sha256_file(STAGE_DIR["z1"] / "models" /
                                    f"yetirank__{set_id('full', K_FULL)}.pkl"),
        "importance_kind": "PredictionValuesChange",
        "importance_sha256": sha256_text(json.dumps(weights, sort_keys=True)),
        "importance": weights,
        "sets": importance_sets(order),
    }
    digest = write_manifest(OUT / "feature_sets_importance.json", payload, indent=None)
    print(f"feature_sets_importance.json: {len(payload['sets'])} наборов, "
          f"sha256 {digest[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
