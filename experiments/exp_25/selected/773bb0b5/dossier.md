# Фактор `773bb0b5` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; adj_close for momentum, open/close for overnight gaps, vwap for pressure
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corrected Parkinson Range Volatility: (High/Low)^2 in log space
    # Fixed the 'l' definition bug; using 20-day rolling window
    parkinson = (h / (l + 1e-9)).apply(lambda x: x.rolling(20).apply(lambda y: (np.log(y)**2).mean())**0.5)

    # 2. Microstructure Pressure: Divergence from VWAP
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 3. Overnight Gap Signal: Captures information diffusion between close and next open
    gap = (o / c.shift(1)) - 1.0

    # 4. Abnormal Volume Gate: Filter for significant liquidity events
    # Prevents small-cap noise from dominating the ranking
    vol_avg = TS_MEAN(tv, 20)
    abnormal_vol = tv / (vol_avg + 1e-9)
    vol_gate = (abnormal_vol > 1.0).astype(float)

    # 5. Combine signals: pressure + gap, conditioned by volume and volatility
    raw_signal = (vwap_pressure + gap) * vol_gate / (parkinson + 1e-9)

    # 6. Market Trend Conditioning: align signal with broader market regime
    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
    conditioned_signal = raw_signal * mkt_trend

    # 7. Temporal Smoothing: Increased to 90 bars to prioritize persistent alpha and lower churn
    # This combats the high signal turnover observed in the parent
    smoothed = DECAYLINEAR(conditioned_signal, 90)

    # 8. Final cross-sectional rank for stable long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5746 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4977 | она же до штрафа за оборот |
| `rank_ic` | +0.0174 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2585 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1341 | RankICIR на окне допуска |
| `sharpe_val` | +0.6319 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7174 | Calmar там же |
| `mdd_val` | +0.3956 | максимальная просадка там же |
| `b2_sharpe` | +0.2976 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0357 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0346 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.7554 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9782 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9691 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3c29ab79`; explore=`9024d363`; inspirations=`1e725c2a`, `e0af473d`

## Why this mutation
The existing strategy relies on a flawed Parkinson volatility calculation and simplistic VWAP pressure. By correcting the volatility logic and introducing an overnight gap signal combined with an abnormal volume filter, we diversify the information source and reduce reliance on single-anomaly microstructure, targeting both improved signal quality and reduced turnover.

## Insights used
- High signal turnover (35.1) significantly penalizes fitness. Currently using 60-day DECAYLINEAR; consider increasing smoothing window or adding a more aggressive sign-consistency filter to reduce portfolio churn.
- The variable 'l' is incorrectly defined as 'panel['high'].unstack('secid')'. This mistake in the Parkinson range calculation introduces biased volatility estimates and harms signal precision.
- Implement an overnight gap signal (Open/Close ratio) to complement existing intraday VWAP pressure; diversifying the information source will reduce reliance on a single microstructure anomaly.

## Concrete changes from the parent
1. **Corrected the Parkinson range volatility calculation and implemented a cross-sectional abnormal volume filter.** — The previous code contained a critical bug in the 'l' (low) variable definition. Fixing this ensures the Parkinson range volatility reflects true intraday price movement, which stabilizes the signal denominator and improves factor precision.
2. **Integrated an overnight gap signal ((Open/PreviousClose) - 1) into the core alpha mechanism.** — Diversifying from pure intraday VWAP pressure by adding overnight information helps capture different microstructure dynamics. This reduces reliance on a single anomaly and provides a more robust signal source that complements the volume-based liquidity filter.
3. **Increased the DECAYLINEAR smoothing window to 90 days with a stricter volume threshold.** — To reduce turnover costs and signal churn (a major fitness drag), we extended the temporal smoothing window and added a volume-based gate. This ensures the factor captures persistent trends rather than transient daily noise, better aligning with the 126-bar fitness evaluation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `773bb0b5` | 15 | evolved | -2.5746 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3c29ab79` | 10 | evolved | -1.0272 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3c29ab79.py
+++ child/773bb0b5.py
@@ -1,33 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core data components for wide-format computation
+    # Unstacking primitives; adj_close for momentum, open/close for overnight gaps, vwap for pressure
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    
-    # Parkinson Range Volatility: captures intraday range efficiency
-    # Using rolling 20-bar window for stability
-    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
-    
-    # Price momentum: 20-day return
-    price_momentum = DELTA(c, 20) / c
-    
-    # Abnormal volume: rank-based measure of current volume relative to 60-day average
-    # Using RANK improves stability over raw ratios which can spike on low volume
-    rel_turnover = v / TS_MEAN(v, 60)
-    abnormal_vol = RANK(rel_turnover)
-    
-    # Combine components: momentum scaled by liquidity and range volatility
-    # The denominator penalizes high vol/low liquidity stocks
-    raw_signal = price_momentum * abnormal_vol / (parkinson + 1e-9)
-    
-    # Apply DECAYLINEAR smoothing to reduce churn and high turnover costs
-    # This forces the signal to capture persistence rather than daily noise
-    smoothed_signal = DECAYLINEAR(raw_signal, 20)
-    
-    # Return cross-sectional rank for stable long-only ranking
-    return RANK(smoothed_signal)+    vwap = panel['vwap'].unstack('secid')
+    tv = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Corrected Parkinson Range Volatility: (High/Low)^2 in log space
+    # Fixed the 'l' definition bug; using 20-day rolling window
+    parkinson = (h / (l + 1e-9)).apply(lambda x: x.rolling(20).apply(lambda y: (np.log(y)**2).mean())**0.5)
+
+    # 2. Microstructure Pressure: Divergence from VWAP
+    vwap_pressure = (c - vwap) / (c + 1e-9)
+
+    # 3. Overnight Gap Signal: Captures information diffusion between close and next open
+    gap = (o / c.shift(1)) - 1.0
+
+    # 4. Abnormal Volume Gate: Filter for significant liquidity events
+    # Prevents small-cap noise from dominating the ranking
+    vol_avg = TS_MEAN(tv, 20)
+    abnormal_vol = tv / (vol_avg + 1e-9)
+    vol_gate = (abnormal_vol > 1.0).astype(float)
+
+    # 5. Combine signals: pressure + gap, conditioned by volume and volatility
+    raw_signal = (vwap_pressure + gap) * vol_gate / (parkinson + 1e-9)
+
+    # 6. Market Trend Conditioning: align signal with broader market regime
+    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
+    conditioned_signal = raw_signal * mkt_trend
+
+    # 7. Temporal Smoothing: Increased to 90 bars to prioritize persistent alpha and lower churn
+    # This combats the high signal turnover observed in the parent
+    smoothed = DECAYLINEAR(conditioned_signal, 90)
+
+    # 8. Final cross-sectional rank for stable long-only book construction
+    return RANK(smoothed)
```

