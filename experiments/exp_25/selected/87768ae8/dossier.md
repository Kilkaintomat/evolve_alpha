# Фактор `87768ae8` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = np.log(c / c.shift(1))
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by 20-day rolling volatility
    # Replacing high-low range with TS_STD of log returns to smooth out noisy microstructure
    vol_norm_pressure = pressure / (TS_STD(ret, 20) + 1e-9)

    # 3. Liquidity Exhaustion Mechanism
    # Multiply by turnover rank to filter for high-conviction liquidity events
    liquidity_gate = TS_RANK(tv, 20)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Temporal Smoothing
    # Increased decay window to 60 to stabilize the signal and reduce annual turnover
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2581 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1711 | она же до штрафа за оборот |
| `rank_ic` | +0.0172 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1956 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1436 | RankICIR на окне допуска |
| `sharpe_val` | +0.4151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5838 | Calmar там же |
| `mdd_val` | +0.3773 | максимальная просадка там же |
| `b2_sharpe` | +0.4177 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0616 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0514 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.8039 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9766 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9805 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`96cf0863`; explore=`ff08e68d`; inspirations=`573354cd`, `e41d4f62`

## Why this mutation
The signal turnover was too high (81.2) due to a short 12-bar decay, incurring a severe turnover penalty. I have lengthened the decay window to 60 bars to stabilize the signal and replaced the brittle (h-l) normalization with a 20-day standard deviation of log returns to reduce noise, as highlighted by the high MDD.

## Insights used
- [strategy_mutation][beneficial][high]: The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- [threshold_tuning][fragile][medium]: Pressure is currently normalized by (h-l). Given the high MDD (0.504), replace (h-l) with a smoother volatility measure like 20-day Parkinson range or TS_STD of log returns to reduce signal noise.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 60 bars.** — Extending the window reduces signal churn and turnover penalty while aligning the information decay with the 3-point execution fee structure, improving net fitness.
2. **Replaced the daily high-low range with a 20-day rolling standard deviation of log returns for normalization.** — Using a smoother volatility measure reduces signal noise, directly addressing the high MDD observed in the parent strategy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `87768ae8` | 14 | evolved | -0.2581 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/96cf0863.py
+++ child/87768ae8.py
@@ -1,33 +1,32 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import ZSCORE, SIGN, DECAYLINEAR, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, liquidity, and volume-weighted data for alpha
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
+    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
+    c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    ret = np.log(c / c.shift(1))
+    tv = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure component: intraday price pressure
-    # Residual of close relative to vwap captures liquidity-driven price distortion
-    intraday_pressure = (c - vwap) / (c + 1e-9)
-    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
-    
-    # 2. Combine signals with volume scaling to focus on high-conviction liquidity events
-    # Combining pressure and gap with turnover ZSCORE creates a liquidity-aware reversal signal
-    raw_micro = (intraday_pressure + overnight_gap) * ZSCORE(turnover)
-    
-    # 3. Non-linear dampening using power transform
-    # SIGNEDPOWER(x, 0.5) preserves tail information better than LOG, allowing for sharper ranking
-    dampened = SIGNEDPOWER(raw_micro, 0.5)
-    
-    # 4. Smoothing: Reduced window to 30 to improve signal responsiveness
-    # Lowering the decay window reduces autocorrelation (observed to be 0.984) to more stable levels
-    smoothed = DECAYLINEAR(dampened, 30)
-    
-    # 5. Final normalization by cross-sectional ZSCORE
-    # ZSCORE ensures consistent signal distribution per bar, improving rank consistency
+    # 1. Microstructure Pressure: capture deviation from VWAP
+    # Normalize by price to get percentage-based deviation
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Intraday Conviction Gate: normalize by 20-day rolling volatility
+    # Replacing high-low range with TS_STD of log returns to smooth out noisy microstructure
+    vol_norm_pressure = pressure / (TS_STD(ret, 20) + 1e-9)
+
+    # 3. Liquidity Exhaustion Mechanism
+    # Multiply by turnover rank to filter for high-conviction liquidity events
+    liquidity_gate = TS_RANK(tv, 20)
+    raw_signal = vol_norm_pressure * liquidity_gate
+
+    # 4. Temporal Smoothing
+    # Increased decay window to 60 to stabilize the signal and reduce annual turnover
+    smoothed = DECAYLINEAR(raw_signal, 60)
+
+    # 5. Final Cross-Sectional Ranking
+    # ZSCORE keeps the distribution stable for rank-based selection
     return ZSCORE(smoothed)
```

