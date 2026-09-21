"""GMM на общих координатах E: вероятностный метод основной решётки.

Назначение: 20 независимых запусков `sklearn.mixture.GaussianMixture` на неизменных
            координатах `E`, жёсткие labels по argmax posterior, канонический
            результат по максимальному `lower_bound_` и полная диагностика.
Входы:      float64-координаты `E` (n_factors × dim) и список fid к их строкам.
Выходы:     PartitionRun / PartitionResult общего интерфейса из partitions.py;
            у прогонов, удовлетворяющих exact-K, ещё и канонизированный posterior.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.8, п.9, п.11, п.12 и §7.3 (S4).

Направление objective — единственное место, где GMM расходится с остальными
методами: `objective` хранит ровно `lower_bound_`, то есть усреднённую на объект
нижнюю границу log-likelihood, и канонический прогон выбирается по её **максимуму**.
Знак не инвертируется: колонка `objective` в `partition_runs.csv` обязана численно
совпадать с величиной, названной в `native_objective` (§3.4 п.12).

Полный log-likelihood, BIC, AIC, средняя entropy posterior и минимальная диагональная
ковариация — method-specific диагностика, а не критерий победы. Несходимость и
ковариация, для которой регуляризатор не меньше оценённой собственной
дисперсии (`min_cov_excess <= reg_covar`), дают WARN и ретюнинга не вызывают:
`max_iter`, `tol`, `reg_covar` и `init_params` заморожены до расчёта.

Пустая hard-компонента — нарушение exact-K и потому BLOCKED всей пары (gmm, K):
hard-разбиение содержит меньше K кластеров, сравнивать его с остальными нельзя.
Заполнять компоненту или перераспределять объекты постфактум запрещено (§3.4 п.9).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.mixture import GaussianMixture

from . import partitions

ALGORITHM = "gmm"

#: замороженные параметры sklearn; зеркалят methods.gmm.params в config.json
PARAMS: dict[str, Any] = {
    "covariance_type": "diag",
    "reg_covar": 1e-06,
    "init_params": "kmeans",
    "n_init": 1,
    "max_iter": 1000,
    "tol": 1e-06,
}

#: methods.gmm.native_objective — GaussianMixture.lower_bound_ как есть
NATIVE_OBJECTIVE = "lower_bound_per_sample"
#: methods.gmm.objective_direction — канонический прогон максимизирует lower_bound_
OBJECTIVE_DIRECTION = "max"
#: methods.gmm.seeds
SEEDS: tuple[int, ...] = tuple(range(20))
#: methods.gmm.posterior.entropy_units
ENTROPY_UNITS = "nats"
#: methods.gmm.hard_labels
HARD_LABELS = "argmax_posterior"


def posterior_entropy(proba: np.ndarray) -> np.ndarray:
    """Entropy posterior каждого объекта в натуральных единицах.

    `−Σ p·log p` по компонентам, слагаемое `0·log 0 = 0` по соглашению контракта.
    Оба аргумента `np.where` вычисляются целиком, поэтому `log(0) = -inf` придётся
    подавить явно — само нулевое слагаемое в сумму не попадает.
    """
    values = np.asarray(proba, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(values > 0.0, values * np.log(values), 0.0)
    return np.asarray(-terms.sum(axis=1), dtype=np.float64)


def min_cov_eigenvalue(model: GaussianMixture) -> float:
    """Минимальное собственное значение ковариаций компонент.

    При `covariance_type="diag"` ковариация каждой компоненты диагональна, поэтому
    её собственные значения — это сами элементы `covariances_`, а минимум по всем
    компонентам берётся одним `min`. Ниже `reg_covar` значение не опускается: sklearn
    прибавляет регуляризацию на M-шаге. Регуляризованное наблюдение сохраняется в
    `min_cov_eigenvalue`, а содержательный WARN использует `min_cov_excess`.
    """
    return float(np.asarray(model.covariances_, dtype=np.float64).min())


def min_cov_excess(model: GaussianMixture) -> float:
    """Smallest unregularized diagonal variance estimated by sklearn.

    ``GaussianMixture(covariance_type='diag')`` stores the estimated variance plus
    ``reg_covar``.  Subtracting that registered floor makes the degeneracy check
    sensitive to components whose intrinsic variance is merely small, rather than
    only to exact float64 cancellation at the floor.
    """
    return min_cov_eigenvalue(model) - float(PARAMS["reg_covar"])


def _converged(model: GaussianMixture) -> bool:
    """PASS `checks.gmm_convergence`: `converged_ == True and n_iter_ < max_iter`."""
    return bool(model.converged_) and int(model.n_iter_) < int(PARAMS["max_iter"])


def _diagnostics(model: GaussianMixture, x: np.ndarray, proba: np.ndarray, *,
                 labels: np.ndarray, k: int, seed: int, exact_k_ok: bool,
                 component_map: dict[Any, int]) -> dict[str, Any]:
    """Диагностика прогона GMM по §3.4 п.8; структурные метрики остаются за S6."""
    sizes = partitions.cluster_sizes(labels, k)
    n_points = int(x.shape[0])
    floor = float(PARAMS["reg_covar"])
    minimum_covariance = min_cov_eigenvalue(model)
    minimum_excess = min_cov_excess(model)
    return {
        "seed": int(seed),
        "random_state": int(seed),
        "native_objective_name": NATIVE_OBJECTIVE,
        "objective_direction": OBJECTIVE_DIRECTION,
        "hard_labels": HARD_LABELS,
        "lower_bound_per_sample": float(model.lower_bound_),
        "log_likelihood_total": float(model.score(x)) * n_points,
        "bic": float(model.bic(x)),
        "aic": float(model.aic(x)),
        "mean_posterior_entropy": float(posterior_entropy(proba).mean()),
        "entropy_units": ENTROPY_UNITS,
        "min_cov_eigenvalue": minimum_covariance,
        "min_cov_excess": minimum_excess,
        "reg_covar": floor,
        "cov_at_reg_floor": bool(minimum_covariance <= floor),
        "cov_regularizer_dominates": bool(minimum_excess <= floor),
        "converged": bool(_converged(model)),
        "sklearn_converged": bool(model.converged_),
        "n_iter": int(model.n_iter_),
        "max_iter": int(PARAMS["max_iter"]),
        "n_samples": n_points,
        "n_features": int(x.shape[1]),
        "n_clusters_found": int(np.unique(np.asarray(labels)).size),
        "n_empty_hard_components": int(sum(1 for size in sizes if size == 0)),
        "exact_k_ok": bool(exact_k_ok),
        "cluster_sizes": sizes,
        # какая исходная компонента sklearn стала каким каноническим кластером
        "component_id_by_cluster": {int(canonical): int(raw)
                                    for raw, canonical in component_map.items()},
        "params": dict(PARAMS),
    }


def fit_once(x: np.ndarray, k: int, *, fids: Sequence[str],
             seed: int) -> partitions.PartitionRun:
    """Один прогон одного сида: EM с `n_init = 1` и hard labels по argmax posterior."""
    if seed is None:
        raise partitions.PartitionError(
            f"{ALGORITHM} недетерминирован: seed обязателен, мультистарт даёт "
            f"только инициализация"
        )
    coordinates, n_clusters, fid_tuple = partitions.check_coordinate_inputs(x, k, fids=fids)
    sorted_x, sorted_fids, _order, inverse = partitions.sorted_rows(coordinates, fid_tuple)

    model = GaussianMixture(n_components=n_clusters, random_state=int(seed), **PARAMS)
    model.fit(sorted_x)
    proba = np.asarray(model.predict_proba(sorted_x), dtype=np.float64)
    # исходные номера компонент sklearn: их же несут столбцы posterior, поэтому в
    # make_run уходят именно они, а не уже перенумерованные labels
    raw_labels = np.asarray(np.argmax(proba, axis=1), dtype=np.int64)

    component_map = partitions.canonical_label_map(raw_labels, sorted_fids)
    canonical = np.asarray([component_map[value] for value in raw_labels.tolist()],
                           dtype=np.int64)
    exact_k_ok = partitions.is_exact_k(canonical, n_clusters)
    diagnostics = _diagnostics(
        model, sorted_x, proba, labels=canonical, k=n_clusters, seed=int(seed),
        exact_k_ok=exact_k_ok, component_map=component_map,
    )
    return partitions.make_run(
        raw_labels, algorithm=ALGORITHM, k=n_clusters, fids_sorted=sorted_fids,
        inverse=inverse, seed=int(seed), objective=float(model.lower_bound_),
        medoids=(), converged=_converged(model), n_iter=int(model.n_iter_),
        diagnostics=diagnostics, posterior=proba,
        # exact-K у gmm — runtime-гейт: пустая hard-компонента обязана сначала
        # попасть в диагностику, а блокировку всей пары выставляет fit_partition
        enforce_exact_k=False,
    )


def fit_partition(x: np.ndarray, k: int, *, fids: Sequence[str],
                  seeds: Sequence[int] | None = None) -> partitions.PartitionResult:
    """Ансамбль всех 20 сидов; канонический выбирается по максимуму `lower_bound_`.

    Пустая hard-компонента хотя бы у одного сида блокирует пару (gmm, K) целиком:
    контракт требует все 20 разбиений для `ARI_seed`, а ансамбль с дырой сравнивать
    не с чем. Диагностика проблемного сида при этом сохраняется полностью.
    """
    used = SEEDS if seeds is None else tuple(int(value) for value in seeds)
    if not used:
        raise partitions.PartitionError(f"{ALGORITHM}: список сидов пуст")
    runs = tuple(fit_once(x, k, fids=fids, seed=seed) for seed in used)
    return partitions.build_result(
        algorithm=ALGORITHM, k=partitions.check_k(k, len(fids)), fids=fids, runs=runs,
        direction=OBJECTIVE_DIRECTION, enforce_exact_k=False,
    )
