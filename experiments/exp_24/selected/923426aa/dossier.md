# Фактор `923426aa` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-neutral idiosyncratic return (20-day window)
    # Reduces sensitivity to broad market movements (beta exposure)
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
    # Captured as ZSCORE to ensure stable cross-sectional distribution
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Capture information flow outside trading sessions 
    # Normalization by prev_c provides percentage change scale
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 4. Parkinson Volatility: Measure of intraday range volatility
    # Use raw logs squared to capture extreme moves without excessive suppression
    p_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
    vol_dampener = ZSCORE(p_vol)

    # 5. Signal Assembly: Combine components with additive logic
    # Using ZSCORE for each ensures equal weight contribution regardless of feature scale
    # We subtract vol_dampener as higher vol often correlates with lower risk-adjusted return
    raw_signal = ZSCORE(res_ret) + 0.5 * pressure + 0.5 * gap - 0.3 * vol_dampener

    # 6. Smoothing: Reduced window (10-day EMA) to capture short-term anomalies
    # This increases reactivity and reduces the lag identified in longer-window variants
    smoothed = EMA(raw_signal, 10)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5351 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7949 | она же до штрафа за оборот |
| `rank_ic` | +0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9596 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3260 | RankICIR на окне допуска |
| `sharpe_val` | +1.4711 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7853 | Calmar там же |
| `mdd_val` | +0.2818 | максимальная просадка там же |
| `b2_sharpe` | +2.4423 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4921 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0957 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +103.9263 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8555 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`86ac325a`; explore=`536697fa`; inspirations=`91914eac`, `a4206fc8`

## Why this mutation
We address the sluggishness and poor beta-neutrality by integrating a faster overnight gap mechanism and re-centering the signal through beta-residualization. By moving from a static EMA(60) to a more reactive approach, we aim to improve RankIC decay while maintaining turnover discipline.

## Insights used
- Factor turnover is excessive (signal_turnover_ann=168.1) relative to current fitness, leading to a high turnover regularizer (0.420). Use EMA or DECAYLINEAR to smooth raw_signal and improve rank autocorrelation.
- The b2_net_pnl is negative (-0.305), suggesting the current microstructure signal is poorly aligned with beta-residual returns. Incorporate mkt_ret with REGBETA to neutralise market exposure before ranking.
- Introduce a target specifically for overnight returns (gap behavior) or cross-sectional lead-lag effects, which are not currently addressed in the signal synthesis logic.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the trailing 20-day beta-adjusted market return from the daily total return.** — This directly addresses the negative b2_net_pnl insight, ensuring the factor captures idiosyncratic stock-specific skill rather than broad market drift.
2. **Added an overnight gap signal (log(open/prev_close)) and integrated it into the signal synthesis as a normalized Z-score component.** — Capturing overnight information leakage diversifies the microstructure signal, providing a faster response to information than purely intraday price pressure.
3. **Reduced signal smoothing window from EMA(60) to EMA(10) and applied Z-score normalization across all components before summation.** — Shortening the window mitigates the signal stagnation (high rank autocorrelation) observed in previous iterations while normalization prevents any single feature from dominating the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `923426aa` | 30 | evolved | +2.5351 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `86ac325a` | 4 | evolved | +1.4414 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/86ac325a.py
+++ child/923426aa.py
@@ -1,41 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core microstructure inputs: close, open, high, low, vwap, volume, value
+    # Unstack core pricing and volume inputs
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # 1. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
-    exec_pressure = (c - vwap) / (c + 1e-9)
-    
-    # 2. Overnight Gap: Incorporate overnight returns to capture information flow outside trading sessions
-    prev_c = c.shift(1)
-    gap = (o - prev_c) / (prev_c + 1e-9)
-    
-    # 3. Reactive Parkinson Volatility: Use instantaneous daily high-low range as it responds faster to shocks
-    # than rolling volatility standard deviations.
-    parkinson_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
-    
-    # 4. Liquidity: Amihud-style liquidity proxy using value/volume impact
-    impact = (val / (v + 1e-9))
-    
-    # Normalize components using ZSCORE to balance their influence in the final product
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap)
-    z_impact = ZSCORE(1.0 / (impact + 1e-4))
-    z_vol = ZSCORE(1.0 / (parkinson_vol + 1e-9))
-    
-    # Combine signals: Multiplication captures the interaction of these microstructure anomalies
-    # We use ranked combination to maintain stability and low turnover.
-    raw_signal = z_exec * z_gap * z_impact * z_vol
-    
-    # Final cross-sectional ranking provides a stable long-only book input
-    return RANK(raw_signal)+
+    # 1. Beta-neutral idiosyncratic return (20-day window)
+    # Reduces sensitivity to broad market movements (beta exposure)
+    beta = REGBETA(ret, mkt, 20)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 2. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
+    # Captured as ZSCORE to ensure stable cross-sectional distribution
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
+
+    # 3. Overnight Gap: Capture information flow outside trading sessions 
+    # Normalization by prev_c provides percentage change scale
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+
+    # 4. Parkinson Volatility: Measure of intraday range volatility
+    # Use raw logs squared to capture extreme moves without excessive suppression
+    p_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
+    vol_dampener = ZSCORE(p_vol)
+
+    # 5. Signal Assembly: Combine components with additive logic
+    # Using ZSCORE for each ensures equal weight contribution regardless of feature scale
+    # We subtract vol_dampener as higher vol often correlates with lower risk-adjusted return
+    raw_signal = ZSCORE(res_ret) + 0.5 * pressure + 0.5 * gap - 0.3 * vol_dampener
+
+    # 6. Smoothing: Reduced window (10-day EMA) to capture short-term anomalies
+    # This increases reactivity and reduces the lag identified in longer-window variants
+    smoothed = EMA(raw_signal, 10)
+
+    # Final cross-sectional ranking
+    return RANK(smoothed)
```

