"""Общие статистические функции исследовательского слоя.

Первые три функции перенесены КАК ЕСТЬ из `elastic_vs_catranker_AB_test.ipynb`
(секции 9, 11, 18): именно они произвели числа, которые exp33 реплицирует, поэтому
переписывать их нельзя — расхождение в третьем знаке нельзя будет отличить от ошибки
комбайнера. Ниже добавлены три функции, которых в ноутбуке нет и которых требует
предрегистрация exp33: общая матрица блочных индексов (§12: «одни и те же
block-indices для всех сравниваемых рук»), перцентильный CI среднего без годовой
нормировки (§12: «RankIC не annualize-ится») и двусторонний p-value от
null-centered блочного бутстрапа (§14).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS

# В ноутбуке это литерал 252; здесь та же величина из единственного источника контура.
ANN = ANNUAL_BARS

# Сид ноутбука. Он относится только к перенесённой moving_block_bootstrap_diff;
# exp33 задаёт свои сиды явно (33001 для VAL, 33000 для FIT).
NOTEBOOK_SEED = 42


def daily_rankic(score, target, dates):
    """Дневной кросс-секционный Spearman скора против форвардного таргета.

    Отличие от `ic_metrics.ic_series`: здесь есть порог «не меньше 6 имён в баре»,
    иначе бар даёт NaN. `ic_series` такого порога не имеет и считает корреляцию на
    любом непустом пересечении. Расходиться им можно: exp33 реплицирует числа
    ноутбука, а stage2 продолжает жить на `ic_series`, и сводить их в одну функцию
    значило бы поменять поведение допуска задним числом.
    """
    out = {}
    for date in dates:
        pair = pd.concat([score.loc[date].rename('s'), target.loc[date].rename('y')], axis=1).dropna()
        out[date] = pair.s.corr(pair.y, method='spearman') if len(pair) >= 6 else np.nan
    return pd.Series(out, dtype=float)


def perf_metrics(r):
    """Карта портфельных метрик по дневному ряду доходностей (ноутбук, секция 9)."""
    r = r.dropna().astype(float)
    eq = (1.0 + r).cumprod()
    dd = eq / eq.cummax() - 1.0
    years = len(r) / ANN
    cagr = eq.iloc[-1] ** (1.0 / years) - 1.0
    vol = r.std(ddof=1) * np.sqrt(ANN)
    sharpe = r.mean() / r.std(ddof=1) * np.sqrt(ANN)
    downside = r[r < 0]
    sortino = r.mean() / downside.std(ddof=1) * np.sqrt(ANN)
    mdd = -dd.min()
    return {
        'total_return': eq.iloc[-1] - 1.0, 'CAGR': cagr, 'ann_vol': vol,
        'Sharpe': sharpe, 'Sortino': sortino, 'max_drawdown': mdd,
        'Calmar': cagr / mdd if mdd > 0 else np.nan,
        'positive_days': (r > 0).mean(), 'worst_day': r.min(), 'best_day': r.max(),
    }


def moving_block_bootstrap_diff(a, b, block=20, n_boot=10_000, seed=NOTEBOOK_SEED):
    """Годовой CI разности двух дневных рядов (ноутбук, секция 18).

    Годовая нормировка вшита в функцию, поэтому для RankIC ноутбук делил результат
    обратно на ANN. exp33 вместо этого пользуется парой
    `block_index_matrix` + `block_bootstrap_mean`, где нормировки нет вовсе.
    """
    diff = (a - b).dropna().to_numpy(dtype=float)
    n = len(diff)
    rng = np.random.default_rng(seed)
    n_blocks = math.ceil(n / block)
    starts = rng.integers(0, n - block + 1, size=(n_boot, n_blocks))
    means = np.empty(n_boot)
    offsets = np.arange(block)
    for i, row in enumerate(starts):
        idx = (row[:, None] + offsets).ravel()[:n]
        means[i] = diff[idx].mean() * ANN
    return {
        'annualized_mean_diff': diff.mean() * ANN,
        'ci90_low': np.quantile(means, 0.05), 'ci90_high': np.quantile(means, 0.95),
        'ci95_low': np.quantile(means, 0.025), 'ci95_high': np.quantile(means, 0.975),
        'p_diff_le_0': float((means <= 0).mean()),
        'n_days': n, 'block': block, 'n_boot': n_boot,
    }


def block_index_matrix(n: int, *, block: int, n_boot: int, seed: int) -> np.ndarray:
    """Матрица (n_boot, n) индексов moving-block resample.

    Тот же розыгрыш, что в `moving_block_bootstrap_diff`, вынесенный отдельно: одна
    матрица строится один раз и переиспользуется всеми сравниваемыми руками, как
    требует §12. Блоки клеятся подряд и обрезаются до длины ряда.
    """
    rng = np.random.default_rng(seed)
    n_blocks = math.ceil(n / block)
    starts = rng.integers(0, n - block + 1, size=(n_boot, n_blocks))
    offsets = np.arange(block)
    return (starts[:, :, None] + offsets).reshape(n_boot, -1)[:, :n]


def block_bootstrap_mean(x, idx: np.ndarray) -> dict:
    """Наблюдённое среднее ряда и перцентильный 95% CI по готовым блочным индексам."""
    v = np.asarray(x, dtype=float)
    means = v[idx].mean(axis=1)
    return {"mean": float(v.mean()),
            "ci95_low": float(np.quantile(means, 0.025)),
            "ci95_high": float(np.quantile(means, 0.975)),
            "n_days": int(v.size),
            "n_boot": int(idx.shape[0])}


def block_bootstrap_null_p(x, idx: np.ndarray) -> float:
    """Двусторонний p-value контраста при нулевом среднем (§14).

    Ряд центрируется, теми же блоками строится распределение среднего при нуле,
    p = (1 + n(|delta_boot| >= |delta_obs|)) / (B + 1).
    """
    v = np.asarray(x, dtype=float)
    observed = float(v.mean())
    means = (v - observed)[idx].mean(axis=1)
    return float((1 + int(np.sum(np.abs(means) >= abs(observed)))) / (idx.shape[0] + 1))
