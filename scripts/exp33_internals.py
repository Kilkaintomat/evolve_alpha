#!/usr/bin/env python
"""exp33: адаптеры внутреннего устройства моделей — векторы влияния и диагностики.

Раздел 17 предрегистрации: у каждого арма своя НАТИВНАЯ величина влияния
(`sign/K`, ICIR-веса, `coef_`, gain, PredictionValuesChange), и они не лежат на
общей шкале. Здесь они только извлекаются и приводятся к одному порядку fid;
сравнивать их между семействами — задача отчёта, и он делает это рангами.

Раздел 17.1: модель-специфичные поля. `alpha_max` ElasticNet считается на реальной
матрице после `_to_X` и `StandardScaler` с recency-весами, как требует протокол.

Модуль импортируется драйвером, самостоятельной точкой входа не является.
"""
from __future__ import annotations

import numpy as np

_TOP_SHARES = (1, 5, 10)


def native_influence(arm: str, cmb, fids: list[str], *, signs: dict[str, float] | None = None) -> np.ndarray:
    """Нативный вектор влияния арма в порядке `fids` (§17)."""
    if arm == "equal_rank":
        k = len(fids)
        return np.array([signs[fid] / k for fid in fids], dtype=float)
    if arm == "ic_blend":
        return np.array([cmb._icir_by_factor[fid] for fid in fids], dtype=float)
    if arm in ("ridge", "elasticnet"):
        return np.asarray(cmb._model[1].coef_, dtype=float).ravel()
    if arm == "logreg":
        return np.asarray(cmb._model[1].coef_, dtype=float).ravel()
    if arm in ("lightgbm", "lambdarank"):
        return np.asarray(cmb._model.booster_.feature_importance(importance_type="gain"),
                          dtype=float)
    if arm == "xgboost":
        # X подаётся numpy-массивом, поэтому бустер именует признаки f0..f{n-1};
        # признак, не попавший ни в один сплит, в get_score отсутствует.
        score = cmb._model.get_booster().get_score(importance_type="gain")
        return np.array([float(score.get(f"f{i}", 0.0)) for i in range(len(fids))], dtype=float)
    if arm in ("catboost", "yetirank"):
        return np.asarray(cmb._model.get_feature_importance(type="PredictionValuesChange"),
                          dtype=float)
    raise ValueError(f"неизвестный арм {arm!r}")


def concentration(arm: str, v: np.ndarray, fids: list[str]) -> dict:
    """`n_used`, `n_eff`, HHI, top-доли и top-10 fid после нормировки |v|/sum|v| (§17)."""
    a = np.abs(v)
    total = float(a.sum())
    p = a / total if total > 0 else np.zeros_like(a)
    order = np.argsort(-p, kind="stable")
    out = {
        "n_used": int((a > 0).sum()),
        "n_eff": float(total ** 2 / float((v ** 2).sum())) if total > 0 else 0.0,
        "hhi": float((p ** 2).sum()),
    }
    for m in _TOP_SHARES:
        out[f"top{m}_share"] = float(p[order[:m]].sum())
    # У equal_rank модули влияний равны, поэтому упорядочивания top-10 не существует
    # (§17 оговаривает это прямо) — суррогат не подставляем.
    out["top10_fids"] = None if arm == "equal_rank" else [fids[i] for i in order[:10]]
    return out


def _elasticnet_alpha_max(cmb, x_long, y) -> float:
    """max|X_scaled.T @ (w*y)| / (sum(w) * l1_ratio) на реальной обучающей матрице (§17.1)."""
    scaler, mdl = cmb._model
    xs = scaler.transform(cmb._to_X(x_long))
    yv = np.asarray(y, dtype=float)
    w = cmb._sample_weight
    w = np.ones_like(yv) if w is None else np.asarray(w, dtype=float)
    return float(np.max(np.abs(xs.T @ (w * yv))) / (w.sum() * float(mdl.l1_ratio)))


def model_fields(arm: str, cmb, v: np.ndarray, *, xy=None) -> dict:
    """Модель-специфичные поля раздела 17.1."""
    if arm in ("equal_rank", "ic_blend"):
        return {}
    if arm in ("ridge", "logreg"):
        return {"n_zero_coef": int((v == 0.0).sum()),
                "coef_l1": float(np.abs(v).sum()), "coef_l2": float(np.sqrt((v ** 2).sum()))}
    if arm == "elasticnet":
        mdl = cmb._model[1]
        n_iter = int(np.max(np.atleast_1d(mdl.n_iter_)))
        alpha_max = _elasticnet_alpha_max(cmb, *xy)
        return {"n_iter": n_iter, "converged": bool(n_iter < int(mdl.max_iter)),
                "n_zero_coef": int((v == 0.0).sum()),
                "coef_l1": float(np.abs(v).sum()), "coef_l2": float(np.sqrt((v ** 2).sum())),
                "alpha": float(mdl.alpha), "alpha_max": alpha_max,
                "alpha_over_alpha_max": float(mdl.alpha) / alpha_max}
    if arm in ("lightgbm", "lambdarank"):
        booster = cmb._model.booster_
        dump = booster.dump_model()["tree_info"]
        return {"n_trees": int(booster.num_trees()),
                "n_leaves": int(sum(t["num_leaves"] for t in dump)),
                "n_features_in_split": int((v > 0).sum())}
    if arm == "xgboost":
        booster = cmb._model.get_booster()
        trees = booster.get_dump()
        return {"n_trees": len(trees),
                "n_leaves": int(sum(t.count("leaf=") for t in trees)),
                "n_features_in_split": int((v > 0).sum())}
    if arm in ("catboost", "yetirank"):
        return {"n_trees": int(cmb._model.tree_count_),
                "depth": int(cmb._model.get_all_params()["depth"]),
                "n_features_in_split": int((v > 0).sum())}
    raise ValueError(f"неизвестный арм {arm!r}")


def influence_record(arm: str, cmb, fids: list[str], *, signs=None, xy=None) -> dict:
    """Полная запись `influence/<arm>__<set_id>.json` плюс поля для internals.csv."""
    v = native_influence(arm, cmb, fids, signs=signs)
    if v.shape != (len(fids),):
        raise ValueError(f"{arm}: вектор влияния {v.shape} против {len(fids)} фич")
    record = {"arm": arm, "kind": _KIND[arm], "fids": fids, "native": [float(x) for x in v]}
    record.update(concentration(arm, v, fids))
    record["model_fields"] = model_fields(arm, cmb, v, xy=xy)
    return record


_KIND = {"equal_rank": "sign_over_k", "ic_blend": "icir",
         "ridge": "coef", "elasticnet": "coef", "logreg": "coef",
         "lightgbm": "gain", "lambdarank": "gain", "xgboost": "gain",
         "catboost": "pvc", "yetirank": "pvc"}
