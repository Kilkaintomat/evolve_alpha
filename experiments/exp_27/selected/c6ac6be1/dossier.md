# Фактор `c6ac6be1` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives and unstack for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved volatility estimation using Parkinson range
    # Parkinson range uses high/low to capture intraday dispersion more robustly than close-to-close std
    parkinson_vol = np.sqrt(np.log(high / low + 1e-9)**2 / (4 * np.log(2)))
    vol_adj = TS_MEAN(parkinson_vol, 20) + 1e-6

    # 2. Microstructure: VWAP pressure (mean reversion)
    vwap_pressure = (close / vwap - 1) / vol_adj

    # 3. Volatility-adjusted overnight gap (information risk)
    # Normalize gap by its own 20-bar volatility to filter noise
    raw_gap = (open_p / SHIFT(close, 1)) - 1
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)

    # 4. Macro-regime interaction
    # Use 20-day USDRUB trend to capture liquidity-sensitive regimes
    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    
    # 5. Hybrid signal construction
    # Combine microstructure and macro signals, interaction captures regime-dependent inefficiencies
    raw_signal = (vwap_pressure + gap) * (1 + macro_trend)

    # 6. Smoothing to reduce churn and meet turnover constraints
    # DECAYLINEAR(60) provides a robust persistence profile for institutional alpha
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional ranking
    # Normalize for stable beta-neutral projection and distribution consistency
    return ZSCORE(RANK(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2997 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2107 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0550 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1471 | RankICIR на окне допуска |
| `sharpe_val` | +0.7892 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0229 | Calmar там же |
| `mdd_val` | +0.3126 | максимальная просадка там же |
| `b2_sharpe` | +1.7466 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2852 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0765 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.6170 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9781 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8105 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c82649ca`; explore=`a99cecc0`; inspirations=`5b4a34a7`, `b0cda04f`

## Why this mutation
I am introducing a robust volatility-adjusted gap signal and optimizing the turnover penalty using DECAYLINEAR to improve the Martin Ratio. The inclusion of Parkinson Range volatility addresses the fragility of current standard deviation measures, aligning with beneficial microstructure research.

## Insights used
- [turnover_reduction]
- [microstructure_tuning]
- [feature_engineering]

## Concrete changes from the parent
1. **Replaced simple standard deviation with Parkinson Range volatility across microstructure signals to better capture intraday noise.** — Parkinson Range provides a more robust estimate of daily volatility by using high-low ranges rather than simple closing price variance, which helps in better normalization of the vwap-pressure signal.
2. **Implemented volatility-adjusted overnight gap using 20-day standard deviation.** — Normalizing the overnight gap by its own recent volatility ensures that large gaps in low-volatility regimes are weighted differently from volatility-driven noise, improving signal-to-noise ratio.
3. **Switched from EMA(60) to DECAYLINEAR(60) for signal smoothing to reduce turnover.** — DECAYLINEAR provides a more controlled decay profile than EMA, effectively reducing signal churn and lowering the turnover regularizer penalty, which is crucial for improving the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c6ac6be1` | 7 | evolved | -0.2997 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c82649ca.py
+++ child/c6ac6be1.py
@@ -1,38 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, SLOPE_T
+from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and liquidity metrics for signal construction
+    # Extract primitives and unstack for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Improved volatility estimation using Parkinson range
+    # Parkinson range uses high/low to capture intraday dispersion more robustly than close-to-close std
+    parkinson_vol = np.sqrt(np.log(high / low + 1e-9)**2 / (4 * np.log(2)))
+    vol_adj = TS_MEAN(parkinson_vol, 20) + 1e-6
+
+    # 2. Microstructure: VWAP pressure (mean reversion)
+    vwap_pressure = (close / vwap - 1) / vol_adj
+
+    # 3. Volatility-adjusted overnight gap (information risk)
+    # Normalize gap by its own 20-bar volatility to filter noise
+    raw_gap = (open_p / SHIFT(close, 1)) - 1
+    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)
+
+    # 4. Macro-regime interaction
+    # Use 20-day USDRUB trend to capture liquidity-sensitive regimes
+    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1
     
-    # 1. Microstructure: VWAP-to-Close deviation captures intraday buying/selling pressure
-    # Deviation from vwap is a common indicator of institutional execution imbalance
-    vwap_pressure = (close - vwap) / (close + 1e-9)
-    
-    # 2. Liquidity conditioning: Amihud liquidity proxy
-    # Normalize pressure by return impact to focus on signal-rich liquid names
-    amihud = np.abs(ret) / (value + 1e-6)
-    
-    # 3. Momentum component: 20-day price trend
-    # Capture medium-term trend to provide a hedge against short-term noise
-    momentum = SLOPE_T(close, 20)
-    
-    # 4. Integrate signals: Hybrid Alpha
-    # Blend pressure and trend with an liquidity-dampening factor
-    raw_signal = (vwap_pressure * 0.4) + (momentum * 0.6)
-    conditioned_signal = raw_signal / (amihud.rolling(20).mean() + 1e-6)
-    
-    # 5. Smoothing for turnover control
-    # Use DECAYLINEAR to reduce turnover regularizer penalty while keeping signal relevant
-    # A 30-bar window provides a balance between decay and persistence
-    smoothed = DECAYLINEAR(conditioned_signal, 30)
-    
-    # 6. Cross-sectional ranking for beta-neutral robustness
-    # Return ranks to ensure the book is always centered and distribution-consistent
-    return RANK(smoothed)+    # 5. Hybrid signal construction
+    # Combine microstructure and macro signals, interaction captures regime-dependent inefficiencies
+    raw_signal = (vwap_pressure + gap) * (1 + macro_trend)
+
+    # 6. Smoothing to reduce churn and meet turnover constraints
+    # DECAYLINEAR(60) provides a robust persistence profile for institutional alpha
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # 7. Final cross-sectional ranking
+    # Normalize for stable beta-neutral projection and distribution consistency
+    return ZSCORE(RANK(smoothed_signal))
```

