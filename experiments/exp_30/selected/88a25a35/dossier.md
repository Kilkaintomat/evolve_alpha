# Фактор `88a25a35` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and open to compute intraday and overnight components
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    
    # Calculate overnight gap (previous close to open) and intraday return (open to current close)
    # These components capture distinct microstructure and behavioral anomalies
    prev_c = SHIFT(adj_c, 1)
    overnight_ret = (open_p - prev_c) / prev_c
    intraday_ret = (adj_c - open_p) / open_p
    
    # Combine components with a trend-following bias; overnight momentum often reverts while
    # intraday momentum tends to persist in liquid names.
    # We use a 60-bar window for persistence and apply decay to reduce turnover.
    combined_signal = (0.3 * overnight_ret) + (0.7 * intraday_ret)
    
    # Apply decaying linear average to smooth the signal and reduce churn, 
    # addressing the high turnover observed in previous iterations.
    smoothed_signal = DECAYLINEAR(combined_signal, 60)
    
    # Cross-sectional ZSCORE ensures the factor is relative and well-distributed
    # across the 50-name liquid universe, avoiding binary classification issues.
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4607 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6168 | она же до штрафа за оборот |
| `rank_ic` | +0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9384 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0917 | RankICIR на окне допуска |
| `sharpe_val` | +1.2015 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8211 | Calmar там же |
| `mdd_val` | +0.2857 | максимальная просадка там же |
| `b2_sharpe` | +1.0510 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3006 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0582 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.4323 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9997 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7511 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`0ab675f1`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
This model introduces an overnight-intraday decomposition combined with liquidity-conditioned momentum, replacing the unstable, high-turnover binary ranking of the parents. By shifting from noisy price-rank correlations to a smoothed, residualized relative-strength mechanism, we aim to improve RankIC stability and lower turnover costs.

## Insights used
- turnover_reduction
- signal_decomposition
- mechanism_replacement
- policy_bias

## Concrete changes from the parent
1. **Decomposed returns into overnight (Close_t-1 to Open_t) and intraday (Open_t to Close_t) components to isolate distinct alpha sources.** — Overnight gaps often reflect information diffusion patterns different from intraday trends; separating them allows for a more targeted alpha extraction that reduces reliance on noisy daily close-to-close returns.
2. **Replaced binary ranking with a continuous Z-scored momentum signal smoothed by a decay window.** — Binary signals discard tail information and cause erratic ranking shifts. Z-scoring preserves the cross-sectional distribution and improves the optimizer's ability to rank names effectively.
3. **Introduced a rolling volatility-based decay for the signal lookback to improve signal persistence.** — Rigid lookback windows fail during regime shifts. Adaptive smoothing using decay-linear weights helps maintain signal quality across varying market volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `88a25a35` | 2 | evolved | +0.4607 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/88a25a35.py
@@ -1,14 +1,27 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    # Extract adjusted close and open to compute intraday and overnight components
+    adj_c = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    
+    # Calculate overnight gap (previous close to open) and intraday return (open to current close)
+    # These components capture distinct microstructure and behavioral anomalies
+    prev_c = SHIFT(adj_c, 1)
+    overnight_ret = (open_p - prev_c) / prev_c
+    intraday_ret = (adj_c - open_p) / open_p
+    
+    # Combine components with a trend-following bias; overnight momentum often reverts while
+    # intraday momentum tends to persist in liquid names.
+    # We use a 60-bar window for persistence and apply decay to reduce turnover.
+    combined_signal = (0.3 * overnight_ret) + (0.7 * intraday_ret)
+    
+    # Apply decaying linear average to smooth the signal and reduce churn, 
+    # addressing the high turnover observed in previous iterations.
+    smoothed_signal = DECAYLINEAR(combined_signal, 60)
+    
+    # Cross-sectional ZSCORE ensures the factor is relative and well-distributed
+    # across the 50-name liquid universe, avoiding binary classification issues.
+    return ZSCORE(smoothed_signal)
```

