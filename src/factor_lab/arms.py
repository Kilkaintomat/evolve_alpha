"""Единственный реестр модельных армов исследовательских контуров.

До этого модуля один и тот же набор моделей был описан трижды и копии разошлись:

  * `research/features_k/scripts/run_topk_ablation.py` — параметры прямо в коде;
  * `research/walkforward/manifests/model_specs.json` — тот же набор в JSON;
  * `scripts/exp33_feature_sets.py:ARMS` — набор с другими `num_leaves`/`iterations`.

Эталоном выбран набор features_k / walkforward (решение от 2026-08-31): на нём
посчитаны задачи «сколько фичей» и «walk-forward», это две трети опубликованных
чисел. Расхождения линии exp33 не стёрты, а вынесены в `EXP33_DIVERGENCE` и
закреплены тестом — иначе они снова разойдутся молча.

Диалекты. Параметры хранятся в родном виде библиотеки (`iterations` у catboost,
`n_estimators` у xgboost). `Combiner` из `factor_portfolio.combiner` говорит на
своём диалекте (`n_estimators` для всего, `min_child_samples` вместо
`min_data_in_leaf`), поэтому для него есть `params_for_combiner`.

Сид и потоки — параметры вызова, а не свойство арма: у lightgbm/xgboost это
`random_state`/`n_jobs`, у catboost — `random_seed`/`thread_count`.
"""
from __future__ import annotations

from typing import Any, Literal

Kind = Literal["no_fit", "linear", "tree", "ranker"]

# ---------------------------------------------------------------- реестр

#: Параметры, определяющие модель. Сид и число потоков сюда не входят.
ARMS: dict[str, dict[str, Any]] = {
    "equal_rank": {
        "kind": "no_fit",
        "library": None,
        "params": {},
        "note": "внутрибарный pct-rank, центрирование, равные модули 1/K, знак с FIT",
    },
    "ic_blend": {
        "kind": "no_fit",
        "library": None,
        "params": {},
        "note": "статические веса ICIR на FIT, L1-нормировка; не ic_blend_rolling",
    },
    "ridge": {
        "kind": "linear",
        "library": "sklearn",
        "params": {"alpha": 1.0, "fit_intercept": False},
        "note": "StandardScaler на TRAIN, transform на VAL",
    },
    "elasticnet": {
        "kind": "linear",
        "library": "sklearn",
        "params": {"alpha": 1e-3, "l1_ratio": 0.5, "fit_intercept": False, "max_iter": 2000},
        "note": "alpha=1e-3 закреплена EXP-004: при 1.0 штраф обнуляет все коэффициенты",
    },
    "logreg": {
        "kind": "linear",
        "library": "sklearn",
        "params": {"C": 1.0, "penalty": "l2", "solver": "lbfgs",
                   "max_iter": 1000, "fit_intercept": False},
        "note": "таргет бинаризуется по знаку",
    },
    "lightgbm": {
        "kind": "tree",
        "library": "lightgbm",
        "params": {"objective": "regression", "num_leaves": 15, "learning_rate": 0.05,
                   "n_estimators": 100, "reg_alpha": 1.0, "reg_lambda": 5.0,
                   "min_child_samples": 30, "subsample": 0.8, "colsample_bytree": 0.8,
                   "verbose": -1},
        "note": "LGBMRegressor",
    },
    "xgboost": {
        "kind": "tree",
        "library": "xgboost",
        "params": {"objective": "reg:squarederror", "max_depth": 3, "learning_rate": 0.05,
                   "n_estimators": 200, "reg_alpha": 1.0, "reg_lambda": 5.0,
                   "min_child_weight": 30, "subsample": 0.8, "colsample_bytree": 0.8,
                   "verbosity": 0},
        "note": "XGBRegressor",
    },
    "catboost": {
        "kind": "tree",
        "library": "catboost",
        "params": {"loss_function": "RMSE", "iterations": 200, "depth": 4,
                   "learning_rate": 0.05, "l2_leaf_reg": 5.0, "verbose": 0,
                   "allow_writing_files": False},
        "note": "CatBoostRegressor; min_data_in_leaf не задан, значит дефолт catboost = 1",
    },
    "lambdarank": {
        "kind": "ranker",
        "library": "lightgbm",
        "params": {"objective": "lambdarank", "num_leaves": 15, "learning_rate": 0.05,
                   "n_estimators": 100, "reg_alpha": 1.0, "reg_lambda": 5.0,
                   "min_child_samples": 30, "verbose": -1},
        "note": "LGBMRanker, 5 градаций релевантности, группы = бары",
    },
    "yetirank": {
        "kind": "ranker",
        "library": "catboost",
        "params": {"loss_function": "YetiRank", "iterations": 200, "depth": 4,
                   "learning_rate": 0.05, "l2_leaf_reg": 5.0, "verbose": 0,
                   "allow_writing_files": False},
        "note": "CatBoost с group_id по барам",
    },
}

ARM_NAMES: tuple[str, ...] = tuple(ARMS)
LEARNED_ARMS: tuple[str, ...] = tuple(n for n, a in ARMS.items() if a["kind"] != "no_fit")

#: Чем набор exp33 отличался от эталона ДО унификации 2026-08-31 (поправка А-2).
#: Опубликованные артефакты `experiments/exp33_feature_pruning/` посчитаны на этих
#: значениях; код с тех пор берёт параметры из реестра, поэтому до пересчёта отчёт
#: и код описывают разные модели. Историческая запись, а не действующий пресет.
ARCHIVED_EXP33_DIVERGENCE: dict[str, dict[str, Any]] = {
    "lightgbm": {"num_leaves": 7},
    "catboost": {"iterations": 100, "min_data_in_leaf": 30},
    "yetirank": {"iterations": 100, "min_data_in_leaf": 30},
}

# ---------------------------------------------------------------- ключи сида и потоков

_SEED_KEY = {"sklearn": None, "lightgbm": "random_state",
             "xgboost": "random_state", "catboost": "random_seed"}
_THREAD_KEY = {"sklearn": None, "lightgbm": "n_jobs",
               "xgboost": "n_jobs", "catboost": "thread_count"}

#: Перевод в диалект `factor_portfolio.combiner.Combiner`.
_COMBINER_ALIAS = {"iterations": "n_estimators", "min_data_in_leaf": "min_child_samples"}

#: Ключи, которые `Combiner` передаёт модели явным аргументом. Если отдать их ещё и
#: через `params`, получится дублирующийся kwarg и TypeError (см. `_fit_sklearn`).
_COMBINER_DROP = {
    "ridge": {"fit_intercept"},
    "elasticnet": {"fit_intercept", "max_iter"},
}

#: Умолчания `Combiner`, отличные от библиотечных: `min_data_in_leaf` он ставит в 30,
#: тогда как у catboost по умолчанию 1. Чтобы диалекты означали одну и ту же модель,
#: такие ключи задаются явно, а не оставляются на умолчание.
_COMBINER_NEUTRALIZE = {
    "catboost": {"min_child_samples": 1},
    "yetirank": {"min_child_samples": 1},
}


def params(name: str, *, seed: int = 0, n_jobs: int = 1) -> dict[str, Any]:
    """Параметры арма в родном диалекте библиотеки, с подставленными сидом и потоками.

    `seed` управляет только стохастикой деревьев (подвыборка строк и столбцов) — это
    не ручка гиперпараметра: по сидам агрегируют, лучший не выбирают.
    """
    arm = _arm(name)
    out = dict(arm["params"])
    library = arm["library"]
    if library is None:
        return out
    seed_key = _SEED_KEY[library]
    thread_key = _THREAD_KEY[library]
    if seed_key:
        out[seed_key] = int(seed)
    if thread_key:
        out[thread_key] = int(n_jobs)
    return out


def params_for_combiner(name: str, *, seed: int = 0) -> dict[str, Any]:
    """Те же параметры в диалекте `Combiner` — та же модель, другие имена ключей.

    Сид подставляется — тело идёт через `params()`, так что в словаре есть
    `random_state` (lightgbm/xgboost) или `random_seed` (catboost). А вот дойдёт ли
    он до модели, зависит от бэкенда: у lightgbm (`lightgbm`, `lambdarank`) и
    catboost (`catboost`, `yetirank`) `Combiner` перезапишет его своим `seed`, а у
    xgboost `_fit_xgboost` сида в базовый словарь не кладёт — там сработает
    подставленный здесь. Значит при переборе сидов через `Combiner(seed=s)` четыре
    сидовых арма поедут за `s`, а xgboost останется на том, что пришёл отсюда
    (у остальных пяти армов сида нет вовсе). Сегодня это ничего не искажает:
    `MODEL_SEED = 0` (`scripts/exp33_feature_sets.py`), и реестр отдаёт
    `random_state=0` — то же, что было в прежнем `arms.json`. Само расхождение
    бэкендов — открытая задача в `Combiner`, а не свойство реестра; см. находку P-9
    в `docs/refactor_findings.md`.

    Чего этот перевод не выравнивает (и не может — это не гиперпараметры):

      * `Combiner` при заданном сиде включает `deterministic`/`force_row_wise`/
        `num_threads=1` у lightgbm, прямой путь их не ставит;
      * `Combiner` умеет взвешивать обучение по свежести (`recency_halflife`) и
        нормировать фичи (`feature_norm`) — у прямого пути этого нет;
      * ранжирующий catboost собирается через `CatBoostRanker`, прямой путь — через
        `CatBoost` с `Pool`.

    Это различия способа обучения, а не набора моделей; они описаны в
    `research/README.md` и решаются отдельно от реестра.
    """
    raw = params(name, seed=seed)
    dropped = _COMBINER_DROP.get(name, frozenset())
    out: dict[str, Any] = {}
    for key, value in raw.items():
        if key in dropped:
            continue
        out[_COMBINER_ALIAS.get(key, key)] = value
    out.update(_COMBINER_NEUTRALIZE.get(name, {}))
    return out


def kind(name: str) -> str:
    return _arm(name)["kind"]


def library(name: str) -> str | None:
    return _arm(name)["library"]


def specs() -> dict[str, Any]:
    """JSON-сериализуемый снимок реестра — для манифестов прогона."""
    return {"models": {name: {"kind": arm["kind"], "library": arm["library"],
                              "params": dict(arm["params"]), "note": arm["note"]}
                       for name, arm in ARMS.items()}}


def _arm(name: str) -> dict[str, Any]:
    try:
        return ARMS[name]
    except KeyError:
        raise KeyError(f"неизвестный арм {name!r}; известные: {', '.join(ARM_NAMES)}") from None
