# Фактор `202d22cd` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Price-Volume Divergence Filter
    # Capture liquidity leakage using correlation between returns and volume (increased to 60-bar to stabilize)
    pv_div = TS_CORR(ret, v, 60)

    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths using a continuous sigmoid; RANK for distribution robustness
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using rank-based sigmoid to map noise metrics to a stable [0, 1] range
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 5. Dividend Seasonality Anchor
    # Uses 60-day relative yield to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 6. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and volatility stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div))

    # 7. Adaptive Smoothing (60-bar DECAYLINEAR)
    # Extended from 20-bar to 60-bar to improve signal freshness/stability trade-off and reduce churn penalty
    smoothed_trend = DECAYLINEAR(combined_signal, 60)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3382 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4475 | она же до штрафа за оборот |
| `rank_ic` | +0.0259 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4332 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0027 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2487 | RankICIR на окне допуска |
| `sharpe_val` | +1.4312 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0650 | Calmar там же |
| `mdd_val` | +0.2346 | максимальная просадка там же |
| `b2_sharpe` | +2.1202 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3461 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0668 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.7175 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9458 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9764 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`af7c81a8`; explore=`a53b1fe3`; inspirations=`aea206d9`, `a5ab777b`

## Why this mutation
The parent factor was suffering from excessive churn due to a short 20-day decay window and sensitive volatility dampeners. I extended the smoothing horizon to 60 days and replaced the sensitive ZSCORE-based dampener with a more robust RANK-based logic to stabilize turnover and improve the turnover regularizer penalty.

## Insights used
- strategy_mutation: High turnover (74.6) is severely penalizing the fitness (turnover_reg: 0.186). The 20-bar DECAYLINEAR smoothing is insufficient. Extend the smoothing horizon to 60-120 bars to improve rank autocorrelation.
- policy_bias_optimization: The vol_dampener uses ZSCORE on Parkinson range volatility. This relative scaling is sensitive to outliers. Replace with a raw rolling standard deviation or percentile rank to increase robustness.
- policy_bias_optimization: The PV-divergence (TS_CORR 20) is adding churn. Increase the window to 60 days to stabilize the filter and reduce the raw autocorrelation of the signal.

## Concrete changes from the parent
1. **Extended decay and correlation windows from 20 to 60 bars.** — Increasing the smoothing horizon reduces signal jitter and turnover, which is critical given the high cost of trading and the regularizer penalty.
2. **Replaced ZSCORE-based volatility dampening with a RANK-based sigmoid transformation.** — ZSCORE is sensitive to outliers and regime shifts; RANK-based mapping provides a consistent, distribution-invariant dampening mechanism across the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `202d22cd` | 26 | evolved | +3.3382 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `af7c81a8` | 1 | seed | +2.2322 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/af7c81a8.py
+++ child/202d22cd.py
@@ -1,11 +1,51 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
+
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+
+    # 3. Price-Volume Divergence Filter
+    # Capture liquidity leakage using correlation between returns and volume (increased to 60-bar to stabilize)
+    pv_div = TS_CORR(ret, v, 60)
+
+    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Suppress unstable price paths using a continuous sigmoid; RANK for distribution robustness
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    # Using rank-based sigmoid to map noise metrics to a stable [0, 1] range
+    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))
+
+    # 5. Dividend Seasonality Anchor
+    # Uses 60-day relative yield to reduce style correlation with pure momentum
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+
+    # 6. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and volatility stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div))
+
+    # 7. Adaptive Smoothing (60-bar DECAYLINEAR)
+    # Extended from 20-bar to 60-bar to improve signal freshness/stability trade-off and reduce churn penalty
+    smoothed_trend = DECAYLINEAR(combined_signal, 60)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

