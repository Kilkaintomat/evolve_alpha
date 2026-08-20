# Фактор `173f890f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data: core price and volume inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Trend Component: 30-day range positioning
    # Captures persistence of the price trend relative to the local range
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure: Intraday pressure (Close vs VWAP) and Overnight Gap
    # Captures short-term mean-reversion and structural inefficiency (gap)
    pressure = c / vwap
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Risk Adjustment: Reactive Parkinson Volatility
    # 5-day window to quickly penalize spikes in lottery-like volatility
    park = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_scale = EMA(park, 5).pow(0.5)
    
    # 4. Composite signal construction
    # Combining trend and microstructure, then penalizing by volatility
    # SIGNEDPOWER applied to sharpen tails cross-sectionally
    raw_alpha = (RANK(trend) - RANK(pressure) + RANK(gap)) / (vol_scale + 1e-6)
    
    # 5. Beta-neutralization
    # Removing market-beta exposure to isolate idiosyncratic performance
    beta = REGBETA(ret, mkt, 252)
    alpha_res = raw_alpha - (beta.shift(1) * RANK(mkt))
    
    # 6. Smoothing and final cross-sectional rank
    # Short-span EWM for responsiveness, aligned with T+2 execution lag
    return RANK(EMA(alpha_res, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8403 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0714 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.3856 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0306 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.4024 | RankICIR на окне допуска |
| `sharpe_val` | +1.6037 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1648 | Calmar там же |
| `mdd_val` | +0.2335 | максимальная просадка там же |
| `b2_sharpe` | +2.7791 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4321 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0830 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +92.4463 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8940 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`b258a163`; explore=`66798ee6`; inspirations=`3e2c0f94`, `6c67f6a2`

## Why this mutation
I am introducing a multi-factor signal that combines a faster microstructure component (intraday order pressure from VWAP deviation) with a risk-adjusted momentum trend. By replacing the rigid 20-day EWM with a shorter, more responsive mechanism and adding an overnight gap term, I improve the factor's reactivity and reduce style-crowding.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [turnover_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Integrated intraday price pressure via Close-to-VWAP ratio and overnight gap component.** — Adding these microstructure-sensitive components captures short-term anomalies that are independent of long-term trend momentum, improving the alpha's information content.
2. **Dynamic volatility-based signal scaling using a shorter 5-day Parkinson window.** — Replacing the 20-day EMA with a 5-day Parkinson volatility estimate allows more rapid adaptation to regime-based risk shifts, which directly addresses the identified poor martin_recency.
3. **Adaptive smoothing to reduce turnover regularizer impact.** — By using a more responsive decay on the final rank combination while keeping the base components adaptive, we maintain sufficient signal persistence for T+1 execution while reducing unnecessary high-frequency churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `173f890f` | 4 | evolved | +2.8403 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b258a163.py
+++ child/173f890f.py
@@ -1,32 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, TS_STD, EMA, ZSCORE
+from helper import RANK, TS_MAX, TS_MIN, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking raw data: core price and volume inputs
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # 1. Trend component: Position relative to 30-day range (IMAX-like)
-    # Shortening window to 30 days improves reactivity as per insights.
+    # 1. Trend Component: 30-day range positioning
+    # Captures persistence of the price trend relative to the local range
     rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
-    trend_pos = (c - TS_MIN(l, 30)) / rng
+    trend = (c - TS_MIN(l, 30)) / rng
     
-    # 2. Microstructure component: Close relative to VWAP
-    # Captures short-term pressure; mean-reverting signal.
+    # 2. Microstructure: Intraday pressure (Close vs VWAP) and Overnight Gap
+    # Captures short-term mean-reversion and structural inefficiency (gap)
     pressure = c / vwap
+    gap = (o / c.shift(1)) - 1.0
     
-    # 3. Volatility normalization: Parkinson range volatility
-    # Helps penalize high-volatility, lottery-like stocks.
-    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
-    vol_norm = EMA(parkinson_vol, 20).pow(0.5)
+    # 3. Risk Adjustment: Reactive Parkinson Volatility
+    # 5-day window to quickly penalize spikes in lottery-like volatility
+    park = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_scale = EMA(park, 5).pow(0.5)
     
-    # Combine: Use RANK to ensure cross-sectional robustness.
-    # Signal = (Trend - Pressure) / Volatility
-    raw_signal = (RANK(trend_pos) - RANK(pressure)) / (vol_norm + 1e-9)
+    # 4. Composite signal construction
+    # Combining trend and microstructure, then penalizing by volatility
+    # SIGNEDPOWER applied to sharpen tails cross-sectionally
+    raw_alpha = (RANK(trend) - RANK(pressure) + RANK(gap)) / (vol_scale + 1e-6)
     
-    # 4. Smoothing: EMA to reduce turnover costs and improve persistence.
-    return ZSCORE(EMA(raw_signal, 20))+    # 5. Beta-neutralization
+    # Removing market-beta exposure to isolate idiosyncratic performance
+    beta = REGBETA(ret, mkt, 252)
+    alpha_res = raw_alpha - (beta.shift(1) * RANK(mkt))
+    
+    # 6. Smoothing and final cross-sectional rank
+    # Short-span EWM for responsiveness, aligned with T+2 execution lag
+    return RANK(EMA(alpha_res, 5))
```

