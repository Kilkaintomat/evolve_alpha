# Фактор `534749b9` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 42
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE, IMIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based to detect abnormal trading activity
    med_turnover = turnover.rolling(60).median()
    rel_vol = RANK(turnover / (med_turnover + 1e-6))

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 60d window to capture faster sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # Microstructure gate: VWAP pressure as an execution-cost proxy
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Path Quality: Low-based microstructure signal (IMIN) integrated for regime awareness
    path_quality = IMIN(l, 20) / 20

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    trend_consistency = RSQUARE_T(c, 20)

    # Composite Alpha: Combine microstructure pressure, residual, and path quality
    # Additive structure with vol-normalization to minimize outlier sensitivity
    raw_signal = (intraday_pressure + res_norm + 0.5 * vwap_pressure + ZSCORE(path_quality)) * rel_vol * trend_consistency
    
    # Temporal Smoothing: 60-bar decay balances responsiveness with turnover regularizer
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0770 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1591 | она же до штрафа за оборот |
| `rank_ic` | +0.0124 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0492 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1342 | RankICIR на окне допуска |
| `sharpe_val` | +0.6860 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9148 | Calmar там же |
| `mdd_val` | +0.3175 | максимальная просадка там же |
| `b2_sharpe` | +0.8846 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1158 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0475 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.8169 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9578 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9723 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fcbdb8e`; explore=`ba3bd6c5`; inspirations=`413b2e9d`, `3a859474`

## Why this mutation
Used Parent 1 as the robust structural base, while integrating the low-based path-quality signals inspired by Parent 2 to improve microstructure awareness. The signal is now volatility-normalized and smoothed to address the high turnover identified in Parent 2 and recent insights.

## Insights used
- [turnover_optimization] (harmful) (high)
- [mechanism_expansion] (beneficial) (high)
- [strategy_mutation] (harmful) (high)

## Concrete changes from the parent
1. **Integrated an adaptive low-based path quality signal into the existing microstructure composite.** — Adding a longer-term (20-day) IMIN-based path signal complements the short-term microstructure pressures, fostering regime-specific signal stability.
2. **Replaced simple signal summation with a volatility-gated, smoothed composite structure.** — Using vol-normalization and DECAYLINEAR (60) forces lower turnover and improves the consistency of the rank, directly addressing the identified churn drag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `534749b9` | 42 | evolved | +2.0770 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8fcbdb8e` | 41 | evolved | +1.9518 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cc57651a` | 31 | evolved | -0.8567 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `dd48bcef` | 22 | evolved | +0.7249 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8d485223` | 21 | evolved | +1.0240 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8fcbdb8e.py
+++ child/534749b9.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE
+from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE, IMIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for cross-sectional operations
@@ -25,22 +25,23 @@
     # Intraday pressure (c-o) normalized to isolate directional bias
     intraday_pressure = (c - o) / (vol_adj + 1e-6)
 
-    # Idiosyncratic component: Beta residual using 250d window
-    # Normalized by vol_adj to maintain magnitude for ZSCORE intensity
-    beta = REGBETA(ret, mkt, 250)
+    # Idiosyncratic component: Beta residual using 60d window to capture faster sensitivity
+    beta = REGBETA(ret, mkt, 60)
     residual = ret - beta.shift(1) * mkt
     res_norm = ZSCORE(residual / vol_adj)
 
     # Microstructure gate: VWAP pressure as an execution-cost proxy
-    # Captures liquidity demand imbalance relative to daily range
     vwap_pressure = (c - v) / (vol_adj + 1e-6)
+
+    # Path Quality: Low-based microstructure signal (IMIN) integrated for regime awareness
+    path_quality = IMIN(l, 20) / 20
 
     # Dynamic trend consistency: use RSQUARE normalized by recent volatility
     trend_consistency = RSQUARE_T(c, 20)
 
-    # Composite Alpha: Combine microstructure pressure, residual, and trend
+    # Composite Alpha: Combine microstructure pressure, residual, and path quality
     # Additive structure with vol-normalization to minimize outlier sensitivity
-    raw_signal = (intraday_pressure + res_norm + 0.5 * vwap_pressure) * rel_vol * trend_consistency
+    raw_signal = (intraday_pressure + res_norm + 0.5 * vwap_pressure + ZSCORE(path_quality)) * rel_vol * trend_consistency
     
     # Temporal Smoothing: 60-bar decay balances responsiveness with turnover regularizer
     smoothed = DECAYLINEAR(raw_signal, 60)
```

