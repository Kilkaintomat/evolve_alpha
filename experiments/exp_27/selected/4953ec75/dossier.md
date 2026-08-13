# Фактор `4953ec75` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 48
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    # Using open, low, vwap, and volume to incorporate price-volume interplay
    o = panel['open'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Price Pressure: Intraday reversal logic centered on VWAP
    # Measures the gap between open and VWAP pressure, smoothed to reduce noise
    pressure = (o - vw) / (l + 1e-9)
    
    # 2. Liquidity Scaling: Normalizing by volume to emphasize institutional signals
    # Using volume to dampen noise in low-liquidity spikes
    liquidity_vol = vol.rolling(60).mean()
    scaled_pressure = pressure / (liquidity_vol + 1e-9)

    # 3. Temporal Smoothing: Apply 60-bar DECAYLINEAR to drastically reduce turnover
    # This forces the signal to capture persistent structure rather than high-frequency noise
    smoothed_pressure = DECAYLINEAR(scaled_pressure, 60)

    # 4. Momentum Interaction: Combining price drift with volume-weighted pressure
    # Using delta to capture the rate of change in VWAP to identify trend reversals
    price_momentum = DELTA(vw, 20)
    raw_signal = smoothed_pressure + ZSCORE(price_momentum)

    # 5. Final cross-sectional ranking
    # ZSCORE of the composite provides a robust, continuous signal for the beta-neutral book
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3728 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2293 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3457 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0022 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2056 | RankICIR на окне допуска |
| `sharpe_val` | +1.0566 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4516 | Calmar там же |
| `mdd_val` | +0.2594 | максимальная просадка там же |
| `b2_sharpe` | +2.0750 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3103 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0826 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.3811 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9082 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9741 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`7a37c840`; explore=`15127cf0`; inspirations=`e7482ed0`, `be3c7c40`

## Why this mutation
I have replaced the high-turnover, unstable GREATER-based ranking with a continuous, decay-smoothed interaction between price-based reversal and volume-based liquidity indicators. This addresses the signal exhaustion (IC decay 1.0) and excessive churn (turnover 144.4) by smoothing the inputs over 60-bar windows and using ZSCORE for stable cross-sectional ranking.

## Insights used
- [turnover_optimization]
- [horizon_tuning]
- [mechanism_design]

## Concrete changes from the parent
1. **Replaced binary GREATER ranking with a continuous ZSCORE of a composite signal.** — Binary rankings exhibit high volatility in the cross-section; moving to a continuous ZSCORE allows for a more stable ranking that captures the gradient of the underlying alpha signal.
2. **Increased signal smoothing windows to 60-bar DECAYLINEAR.** — Short-term Delta windows were causing rapid signal exhaustion and high churn. Extending the smoothing horizon directly addresses the ic_decay_horizon issue and stabilizes the signal for beta-neutral book construction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4953ec75` | 48 | evolved | -0.3728 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7a37c840` | 47 | evolved | -1.4652 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e9adc88b` | 22 | evolved | +0.2283 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `82c0bb36` | 20 | evolved | -0.0885 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7a37c840.py
+++ child/4953ec75.py
@@ -1,44 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, ZSCORE, DECAYLINEAR, TS_STD
+from helper import RANK, ZSCORE, DECAYLINEAR, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack necessary primitives
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unpack primitives for signal construction
+    # Using open, low, vwap, and volume to incorporate price-volume interplay
+    o = panel['open'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Abnormal Volume: Normalize liquidity by 60-bar trend to identify shocks
-    vol_ma60 = vol.rolling(60).mean()
-    abnormal_vol = vol / (vol_ma60 + 1e-9)
+    # 1. Price Pressure: Intraday reversal logic centered on VWAP
+    # Measures the gap between open and VWAP pressure, smoothed to reduce noise
+    pressure = (o - vw) / (l + 1e-9)
+    
+    # 2. Liquidity Scaling: Normalizing by volume to emphasize institutional signals
+    # Using volume to dampen noise in low-liquidity spikes
+    liquidity_vol = vol.rolling(60).mean()
+    scaled_pressure = pressure / (liquidity_vol + 1e-9)
 
-    # 2. Volatility-Adjusted VWAP Pressure
-    # Use Parkinson range to normalize pressure by intraday realized volatility
-    log_range = (np.log(high / low)**2) / (4 * np.log(2))
-    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
-    vwap_pressure = ((close / vwap) - 1) / vol_adj
+    # 3. Temporal Smoothing: Apply 60-bar DECAYLINEAR to drastically reduce turnover
+    # This forces the signal to capture persistent structure rather than high-frequency noise
+    smoothed_pressure = DECAYLINEAR(scaled_pressure, 60)
 
-    # 3. Overnight Gap: Incorporate information from non-trading hours
-    overnight_gap = (open_p / close.shift(1)) - 1
+    # 4. Momentum Interaction: Combining price drift with volume-weighted pressure
+    # Using delta to capture the rate of change in VWAP to identify trend reversals
+    price_momentum = DELTA(vw, 20)
+    raw_signal = smoothed_pressure + ZSCORE(price_momentum)
 
-    # 4. Volatility Scaling: Dampen during high volatility to manage drawdowns
-    # Using rolling standard deviation of returns to scale signal intensity
-    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)
-
-    # 5. Composite Signal: Interaction of flow shocks, pressure, and gap
-    # ZSCORE components before interaction to stabilize the beta-neutral projection
-    raw_signal = (ZSCORE(abnormal_vol) * ZSCORE(vwap_pressure)) + ZSCORE(overnight_gap)
-    scaled_signal = raw_signal * vol_scale
-
-    # 6. Temporal Smoothing: Apply 40-bar DECAYLINEAR to drastically reduce turnover
-    # Chosen to hit the <10x turnover target for long-term stability
-    smoothed = DECAYLINEAR(scaled_signal, 40)
-
-    # 7. Final cross-sectional ranking
-    # Output ranking for the beta-neutral projection engine
-    return ZSCORE(RANK(smoothed))+    # 5. Final cross-sectional ranking
+    # ZSCORE of the composite provides a robust, continuous signal for the beta-neutral book
+    return ZSCORE(raw_signal)
```

