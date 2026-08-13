# Фактор `709fb29e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data components for calculation
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)

    # 1. Trend: Beta-residual style momentum using 30-day slope
    # SLOPE_T captures the directional trend component effectively
    price_trend = SLOPE_T(c, 30)

    # 2. Microstructure: Persistence-based divergence
    # Use DECAYLINEAR to smooth mean reversion, reducing signal turnover compared to TS_MEAN
    divergence = (c - vwap) / (c + 1e-9)
    micro_signal = DECAYLINEAR(divergence, 10)

    # 3. Conviction: Abnormal volume combined with Price-Volume correlation
    # CORR tracks institutional buying/selling conviction, improving signal robustness
    abnormal_v = RANK(v / EMA(v, 60)) * RANK(CORR(v, ret, 20))

    # 4. Volatility Normalization: Stable 60-day EMA range dampener
    # Provides a structural risk control mechanism for the signal
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 5. Composite Alpha Construction
    # Combine trend and high-conviction microstructure; prioritize low-vol regimes
    raw_signal = (price_trend * abnormal_v) + micro_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 6. Final Ranking: Cross-sectional ordering for long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3271 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4512 | она же до штрафа за оборот |
| `rank_ic` | +0.0145 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4844 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1583 | RankICIR на окне допуска |
| `sharpe_val` | +0.6595 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8933 | Calmar там же |
| `mdd_val` | +0.3006 | максимальная просадка там же |
| `b2_sharpe` | +0.5193 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0551 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0174 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.6707 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9014 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca8c4f17`; explore=`6e8c30be`; inspirations=`5c6554cc`, `cb562678`

## Why this mutation
To address the high turnover regularizer, I am replacing the reactive 5-day mean-reversion with a decay-based smoothing mechanism and introducing a price-volume correlation to detect institutional flows. This structural change aims to improve signal persistence and Martin ratio while reducing the turnover penalty by prioritizing institutional-backed movements over noise.

## Insights used
- [turnover_optimization]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced reactive TS_MEAN-based microstructure signal with a DECAYLINEAR-smoothed Price-to-VWAP divergence.** — High turnover (48.2) was driven by reactive signals; decay-based smoothing adds persistence and reduces daily churn, directly addressing the turnover penalty.
2. **Added a volume-price correlation component using CORR(volume, ret, 20) to detect institutional conviction.** — Detecting institutional flow helps filter high-conviction trends from volume spikes, improving the quality of the signal and reducing sensitivity to noise-based turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `709fb29e` | 8 | evolved | +1.3271 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ca8c4f17` | 7 | evolved | +1.5459 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ca8c4f17.py
+++ child/709fb29e.py
@@ -1,32 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, EMA, ZSCORE, SHIFT
+from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract core data components for calculation
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    ret = panel['ret'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
 
-    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
-    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
-    trend = IMAX(h, 60) / 60.0
+    # 1. Trend: Beta-residual style momentum using 30-day slope
+    # SLOPE_T captures the directional trend component effectively
+    price_trend = SLOPE_T(c, 30)
 
-    # 2. Fast Mean Reversion: 5-day return reversal component
-    # Reversal signals effectively complement momentum-based indicators
-    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)
+    # 2. Microstructure: Persistence-based divergence
+    # Use DECAYLINEAR to smooth mean reversion, reducing signal turnover compared to TS_MEAN
+    divergence = (c - vwap) / (c + 1e-9)
+    micro_signal = DECAYLINEAR(divergence, 10)
 
-    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
-    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
-    vol_impact = RANK(val) * RANK(ret.abs())
-    
-    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
-    # This allows the model to capture relative strength differences between assets
-    # Weights are chosen to balance trend, reversal, and liquidity impact
-    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)
+    # 3. Conviction: Abnormal volume combined with Price-Volume correlation
+    # CORR tracks institutional buying/selling conviction, improving signal robustness
+    abnormal_v = RANK(v / EMA(v, 60)) * RANK(CORR(v, ret, 20))
 
-    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
-    # A 12-day window balances turnover regularizer costs with the need for low latency
-    return EMA(raw_signal, 12)+    # 4. Volatility Normalization: Stable 60-day EMA range dampener
+    # Provides a structural risk control mechanism for the signal
+    range_vol = EMA(h / l, 60)
+    vol_dampener = ZSCORE(range_vol)
+
+    # 5. Composite Alpha Construction
+    # Combine trend and high-conviction microstructure; prioritize low-vol regimes
+    raw_signal = (price_trend * abnormal_v) + micro_signal
+    final_signal = raw_signal / (1.0 + vol_dampener)
+
+    # 6. Final Ranking: Cross-sectional ordering for long-only book
+    return RANK(final_signal)
```

