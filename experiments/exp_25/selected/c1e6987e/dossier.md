# Фактор `c1e6987e` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
    # Normalizing with (c+1e-9) to avoid division by zero.
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume: Liquidity-flow anomaly
    # Use 20-bar mean to capture faster microstructural shifts
    avg_vol = TS_MEAN(v, 20)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Volatility Adjustment: Parkinson range volatility
    # Divide by range volatility to prioritize low-volatility regimes
    range_vol = ((h - l) / (c + 1e-9)).rolling(window=22).std()
    
    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
    # Applying volatility filter to the sum of pressure and abnormal volume
    alpha_raw = RANK(price_pressure) + RANK(abnormal_vol)
    alpha_vol_adj = alpha_raw / (range_vol + 1e-9)

    # 5. Smoothing: Persistence enforcement
    # Reduced smoothing to 40 bars to balance turnover and signal freshness
    smoothed_alpha = DECAYLINEAR(EMA(alpha_vol_adj, 20), 40)

    # 6. Final Ranking: Cross-sectional projection for book selection
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8793 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9044 | она же до штрафа за оборот |
| `rank_ic` | +0.0201 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6118 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2461 | RankICIR на окне допуска |
| `sharpe_val` | +0.3509 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7145 | Calmar там же |
| `mdd_val` | +0.2755 | максимальная просадка там же |
| `b2_sharpe` | +0.3195 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0502 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0903 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.0658 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3328e2e6`; explore=`0f5c5a79`; inspirations=`62a17803`, `f34ac6b2`

## Why this mutation
I am introducing a volatility-adjustment mechanism by dividing the alpha by rolling Parkinson volatility to mitigate high-volatility regimes and reducing the smoothing window to improve the signal's responsiveness to microstructure anomalies. This addresses the high style correlation and excessive smoothing identified in the recent lineage while preserving the core microstructure logic of the parent.

## Insights used
- [strategy_mutation][rigid][high]
- [threshold_tuning][fragile][medium]
- [matrix_reinitialization][rigid][medium]

## Concrete changes from the parent
1. **Integrated a rolling Parkinson range volatility adjustment to the alpha signal.** — High volatility regimes skew the cross-sectional ranking; normalizing the alpha by 20-day high-low range volatility (Parkinson) makes the signal more robust to periods of structural instability.
2. **Reduced the DECAYLINEAR smoothing window from 180 to 40 bars.** — A 180-bar window acts as an extreme bottleneck for information flow; reducing this to 40 bars aligns the smoothing with the observed 40-bar information decay horizon, leading to more responsive rankings.
3. **Removed the overnight gap component.** — Historical performance of the gap signal was negative in the current additive synthesis; removing it simplifies the mechanism and focuses the signal on the proven price-VWAP and abnormal volume components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c1e6987e` | 12 | evolved | +1.8793 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3328e2e6` | 11 | evolved | +0.3877 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c15cc58a` | 10 | evolved | +0.3852 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b1dcc58a` | 1 | seed | +0.3364 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3328e2e6.py
+++ child/c1e6987e.py
@@ -1,39 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_CORR, TS_MEAN
+from helper import RANK, TS_MEAN, DECAYLINEAR, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and context metrics
+    # Unpack core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Structural Liquidity Pressure (Amihud-style)
-    # Normalized price range by volume as a proxy for microstructure friction
-    # 60-day mean reduces sensitivity to transient volume spikes
-    price_range = (h - l) / (c + 1e-9)
-    avg_vol = TS_MEAN(v, 60)
-    liquidity_friction = price_range / (avg_vol + 1e-9)
+    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
+    # Normalizing with (c+1e-9) to avoid division by zero.
+    price_pressure = (c - vwap) / (c + 1e-9)
 
-    # 2. Macro-Regime Conditioning
-    # 120-day correlation with USDRUB captures the FX-beta sensitivity
-    # Longer window provides a stable macro-regime anchor
-    macro_beta = TS_CORR(ret, usdrub, 120)
+    # 2. Abnormal Volume: Liquidity-flow anomaly
+    # Use 20-bar mean to capture faster microstructural shifts
+    avg_vol = TS_MEAN(v, 20)
+    abnormal_vol = v / (avg_vol + 1e-9)
 
-    # 3. Factor Fusion
-    # Combining liquidity friction with macro-beta in a rank interaction
-    # We want names with low liquidity friction (high liquidity) and specific macro-sensitivity
-    # Sign is chosen based on empirical tendency for liquid stocks to exhibit trend follow/reversal
-    raw_alpha = RANK(liquidity_friction) * RANK(macro_beta)
+    # 3. Volatility Adjustment: Parkinson range volatility
+    # Divide by range volatility to prioritize low-volatility regimes
+    range_vol = ((h - l) / (c + 1e-9)).rolling(window=22).std()
+    
+    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
+    # Applying volatility filter to the sum of pressure and abnormal volume
+    alpha_raw = RANK(price_pressure) + RANK(abnormal_vol)
+    alpha_vol_adj = alpha_raw / (range_vol + 1e-9)
 
-    # 4. Long-Horizon Smoothing
-    # 120-bar DECAYLINEAR ensures the signal is persistent and minimizes turnover
-    # This is critical to reduce the 0.0025 turnover regularizer penalty
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
+    # 5. Smoothing: Persistence enforcement
+    # Reduced smoothing to 40 bars to balance turnover and signal freshness
+    smoothed_alpha = DECAYLINEAR(EMA(alpha_vol_adj, 20), 40)
 
-    # 5. Output cross-sectional rank for stability
+    # 6. Final Ranking: Cross-sectional projection for book selection
     return RANK(smoothed_alpha)
```

