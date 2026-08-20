# Фактор `80941d1d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, DECAYLINEAR, IMAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
    # Using 30-day window to maintain responsiveness to local trend cycles
    trend_signal = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)
    
    # 3. Macro-conditioning: Brent oil trend as continuous regime filter
    # Using a 20-day EMA of returns to capture persistent directional moves
    brent_trend = EMA(brent.pct_change(), 20)
    
    # 4. Volatility Normalization: Replace STD with Parkinson range for tail-risk robustness
    # Range based on log-transformed High/Low spread, smoothed to avoid noise
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # 5. Composite signal creation: Combine momentum, microstructure, and macro regime
    # Using continuous brent_trend multiplier instead of binary mask
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
    
    # 6. Apply volatility normalization and final ranking
    # Using RANK() here ensures cross-sectional stability across symbols
    final_factor = RANK(raw_signal * RANK(vol_scaler))
    
    # 7. Smoothing to reduce churn: Increased decay window to 30 days
    # Long decay significantly reduces annual signal turnover, improving fitness
    return DECAYLINEAR(final_factor, 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6649 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7427 | она же до штрафа за оборот |
| `rank_ic` | +0.0174 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3437 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1535 | RankICIR на окне допуска |
| `sharpe_val` | +1.1911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3185 | Calmar там же |
| `mdd_val` | +0.3098 | максимальная просадка там же |
| `b2_sharpe` | +2.2889 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3310 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0371 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.1032 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9874 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9880 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`8c3a7f3d`; explore=`22a1711b`; inspirations=`06d3619c`, `c91332cb`

## Why this mutation
I am hybridizing the momentum-macro mechanism with a liquidity-conditioned microstructure signal to fix excessive turnover while retaining regime-awareness. By replacing the binary macro-mask with a continuous regime trend and incorporating a Parkinson-range-based volatility denominator, I aim to smooth signal transitions and improve tail-risk management.

## Insights used
- [turnover_optimization]
- [parameter_optimization]
- [new_mechanism]

## Concrete changes from the parent
1. **Increased the signal smoothing decay window from 10 to 30 bars and removed the hard binary macro-regime mask in favor of a continuous trend multiplier.** — High turnover was identified as the primary fitness killer. Increasing the smoothing horizon reduces churn, while transitioning from a binary mask to a continuous multiplier prevents abrupt rank-score shifts.
2. **Replaced the standard deviation volatility normalization with a Parkinson-range-based (High/Low) volatility denominator.** — Parkinson range is a more robust indicator of intraday liquidity stress than standard deviation. Using it as a signal denominator helps dampen volatility in regimes where price swings are noisy rather than directional.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `80941d1d` | 6 | evolved | +1.6649 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c3a7f3d` | 5 | evolved | +1.7016 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c3a7f3d.py
+++ child/80941d1d.py
@@ -1,35 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR
+from helper import RANK, TS_STD, EMA, DECAYLINEAR, IMAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series for cross-sectional operations
+    # Unstacking core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
     brent = panel['brent'].unstack('secid')
     
     # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
+    # Using 30-day window to maintain responsiveness to local trend cycles
     trend_signal = IMAX(h, 30) / 30.0
     
     # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
     pressure = c / vwap.replace(0.0, np.nan)
     
-    # 3. Macro-conditioning: Brent oil trend as a regime filter for MOEX structural sensitivity
-    brent_trend = EMA(brent.pct_change(), 10)
+    # 3. Macro-conditioning: Brent oil trend as continuous regime filter
+    # Using a 20-day EMA of returns to capture persistent directional moves
+    brent_trend = EMA(brent.pct_change(), 20)
     
-    # 4. Composite signal creation: Combine trend, microstructure, and macro tilt
-    # We use 10-day EMA to increase responsiveness per insights on performance bottleneck
+    # 4. Volatility Normalization: Replace STD with Parkinson range for tail-risk robustness
+    # Range based on log-transformed High/Low spread, smoothed to avoid noise
+    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
+    
+    # 5. Composite signal creation: Combine momentum, microstructure, and macro regime
+    # Using continuous brent_trend multiplier instead of binary mask
     raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
     
-    # 5. Volatility Normalization: Prioritize lower-volatility stocks to manage risk
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaler = 1.0 / (vol + 1e-9)
-    
-    # Final ranking with weight stabilization to reduce turnover costs
-    # RANK() before DECAYLINEAR ensures signal persistence without excessive churn
+    # 6. Apply volatility normalization and final ranking
+    # Using RANK() here ensures cross-sectional stability across symbols
     final_factor = RANK(raw_signal * RANK(vol_scaler))
     
-    return DECAYLINEAR(final_factor, 10)+    # 7. Smoothing to reduce churn: Increased decay window to 30 days
+    # Long decay significantly reduces annual signal turnover, improving fitness
+    return DECAYLINEAR(final_factor, 30)
```

