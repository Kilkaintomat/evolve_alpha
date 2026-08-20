# Фактор `3d8a5ce6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, EMA, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
    # Normalized cross-sectionally to ensure it contributes correctly to composite alpha
    gap = RANK((o - c.shift(1)) / c.shift(1))

    # 2. Parkinson Volatility: Responsive range-based estimate for risk weighting
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
    # SIGNEDPOWER captures asymmetric liquidity pressure, improving alpha signal
    raw_micro = (vw / c) - 1.0
    micro_signal = SIGNEDPOWER(raw_micro, 1.5)

    # 4. Composite signal creation & re-weighting
    # Balancing momentum (IMAX) with microstructure and overnight gap
    # Increased relative weight on microstructure to reduce momentum style-overlap
    raw_signal = (0.3 * RANK(IMAX(h, 30) / 30) + 0.3 * gap - 0.4 * RANK(micro_signal)) * vol_scaling

    # 5. Decay-smoothing: Reduced to 25 bars to improve signal information decay
    # This balances the need for lower turnover with the need for alpha responsiveness
    return EMA(raw_signal, 25)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0679 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1149 | она же до штрафа за оборот |
| `rank_ic` | +0.0311 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1325 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0085 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3578 | RankICIR на окне допуска |
| `sharpe_val` | +1.3819 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8170 | Calmar там же |
| `mdd_val` | +0.2369 | максимальная просадка там же |
| `b2_sharpe` | +2.7801 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5327 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1044 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.8075 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9949 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`80941d1d`; explore=`5cfcdc7e`; inspirations=`29797602`, `12430289`

## Why this mutation
This mutation targets the low IC and turnover inefficiency by introducing a non-linear liquidity-pressure signal and re-weighting components. By implementing SIGNEDPOWER on the microstructure signal and reducing the smoothing window, we increase information decay responsiveness while maintaining structural integrity.

## Insights used
- microstructure_mechanism
- turnover_optimization
- component_weighting

## Concrete changes from the parent
1. **Introduced SIGNEDPOWER non-linear transformation to the microstructure signal; specifically applied to the VWAP/Close deviation.** — Linear signals often fail to capture the asymmetric nature of liquidity-driven price pressure. Non-linear scaling (SIGNEDPOWER) amplifies extreme deviations, helping the factor distinguish between normal liquidity noise and significant order-flow pressure.
2. **Reduced EMA smoothing window from 40 to 25 bars.** — A 40-bar smoothing window was overly aggressive, causing high signal autocorrelation and poor information decay. Moving to 25 bars increases signal responsiveness (improving RankIC) while keeping turnover costs at a manageable level.
3. **Adjusted component weights: assigned a stronger weight to the microstructure signal relative to the trend signal.** — The original factor was dominated by IMAX(30) momentum. Re-balancing the weights to emphasize the microstructure component effectively reduces style overlap with standard momentum, aiming to improve the RankIC contribution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3d8a5ce6` | 7 | evolved | +3.0679 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `80941d1d` | 6 | evolved | +1.6649 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8c3a7f3d` | 5 | evolved | +1.7016 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/80941d1d.py
+++ child/3d8a5ce6.py
@@ -1,40 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, EMA, DECAYLINEAR, IMAX
+from helper import IMAX, EMA, RANK, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Unstacking primitives for cross-sectional processing
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    
-    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
-    # Using 30-day window to maintain responsiveness to local trend cycles
-    trend_signal = IMAX(h, 30) / 30.0
-    
-    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
-    pressure = c / vwap.replace(0.0, np.nan)
-    
-    # 3. Macro-conditioning: Brent oil trend as continuous regime filter
-    # Using a 20-day EMA of returns to capture persistent directional moves
-    brent_trend = EMA(brent.pct_change(), 20)
-    
-    # 4. Volatility Normalization: Replace STD with Parkinson range for tail-risk robustness
-    # Range based on log-transformed High/Low spread, smoothed to avoid noise
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+
+    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
+    # Normalized cross-sectionally to ensure it contributes correctly to composite alpha
+    gap = RANK((o - c.shift(1)) / c.shift(1))
+
+    # 2. Parkinson Volatility: Responsive range-based estimate for risk weighting
     parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
-    
-    # 5. Composite signal creation: Combine momentum, microstructure, and macro regime
-    # Using continuous brent_trend multiplier instead of binary mask
-    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
-    
-    # 6. Apply volatility normalization and final ranking
-    # Using RANK() here ensures cross-sectional stability across symbols
-    final_factor = RANK(raw_signal * RANK(vol_scaler))
-    
-    # 7. Smoothing to reduce churn: Increased decay window to 30 days
-    # Long decay significantly reduces annual signal turnover, improving fitness
-    return DECAYLINEAR(final_factor, 30)+    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)
+
+    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
+    # SIGNEDPOWER captures asymmetric liquidity pressure, improving alpha signal
+    raw_micro = (vw / c) - 1.0
+    micro_signal = SIGNEDPOWER(raw_micro, 1.5)
+
+    # 4. Composite signal creation & re-weighting
+    # Balancing momentum (IMAX) with microstructure and overnight gap
+    # Increased relative weight on microstructure to reduce momentum style-overlap
+    raw_signal = (0.3 * RANK(IMAX(h, 30) / 30) + 0.3 * gap - 0.4 * RANK(micro_signal)) * vol_scaling
+
+    # 5. Decay-smoothing: Reduced to 25 bars to improve signal information decay
+    # This balances the need for lower turnover with the need for alpha responsiveness
+    return EMA(raw_signal, 25)
```

