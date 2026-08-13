# Фактор `188b8969` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 48
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Measures institutional execution pressure over a 20-bar horizon
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
    # Normalize volume by its 60-day mean to capture liquidity shocks
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Composite Alpha generation
    # Added Amihud-style liquidity filter (inverse turnover) to exclude erratic volume names
    liquidity_filter = 1.0 / (turnover + 1e-9)
    raw_signal = (vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter)

    # 5. Risk-Managed Scaling
    # Normalize by trailing 60-bar volatility to suppress signal during high-volatility regimes
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal / vola_scale

    # 6. Temporal Smoothing
    # Maintain 60-day decay to keep turnover stable for the beta-neutral book
    smoothed = DECAYLINEAR(scaled_signal, 60)

    # 7. Final cross-sectional rank for stable beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5711 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6707 | она же до штрафа за оборот |
| `rank_ic` | +0.0117 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2275 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1433 | RankICIR на окне допуска |
| `sharpe_val` | +0.8373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1584 | Calmar там же |
| `mdd_val` | +0.2779 | максимальная просадка там же |
| `b2_sharpe` | +0.3677 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0399 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0351 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.8595 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9587 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9830 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`538b77a7`; explore=`64e2198e`; inspirations=`7f3a48da`, `6ce2197e`

## Why this mutation
The current model relies heavily on a price-volume momentum interaction. I am introducing a volatility-scaling mechanism and a liquidity-based filter to suppress signals in regime-inappropriate conditions, aiming to improve the Martin Recency and reduce turnover.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_management][fragile][high]
- [signal_interaction][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-like liquidity filter (volume / turnover ratio) to downweight names with erratic volume during low-conviction regimes.** — This ensures the alpha signal is backed by reliable institutional liquidity, which historically improves the stability of beta-neutral books.
2. **Added a volatility-scaling normalization using a 60-bar standard deviation of returns.** — Scaling by volatility manages risk during high-turbulence periods and mitigates the intermittent large drawdowns reflected in negative Martin recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `188b8969` | 48 | evolved | +3.5711 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `538b77a7` | 47 | evolved | -2.2195 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d9e84b37` | 6 | evolved | +0.9692 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/538b77a7.py
+++ child/188b8969.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, EMA, CORR
+from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitives
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    # Unpack primitives for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    
-    # 1. Microstructure: Price pressure relative to VWAP
-    price_pressure = (close / vwap) - 1
-    
-    # 2. Overnight Gap: Structural micro-drift component
-    # Captured as the return from previous close to current open
-    gap = (open_p / close.shift(1)) - 1
-    
-    # 3. Volatility Normalization: Parkinson range volatility
-    # Smooth range to normalize pressure by realized intraday volatility
-    log_range = (np.log((high / low).clip(lower=1e-6)) ** 2)
-    vol_regime = EMA(log_range, 20).pow(0.5) + 1e-6
-    
-    # 4. Composite signal generation
-    # Interaction of microstructure pressure, flow, and overnight gap
-    # Normalized by vol_regime for cross-sectional consistency
-    flow = CORR(ret, volume, 20)
-    raw_signal = (price_pressure * flow / vol_regime) + gap
-    
-    # 5. Smoothing: 60-bar EMA to stabilize ranks and reduce turnover
-    # Targets the turnover penalty of ~0.231 by reducing churn
-    smoothed = EMA(raw_signal, 60)
-    
-    # 6. Standardization for beta-neutral projection
-    # Final ranking across names per bar
+    turnover = panel['turnover'].unstack('secid')
+    c_prev = c.shift(1)
+
+    # 1. Microstructure Exhaustion: VWAP deviation signal
+    # Measures institutional execution pressure over a 20-bar horizon
+    vwap_pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
+    # Normalize volume by its 60-day mean to capture liquidity shocks
+    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
+    flow_conviction = CORR(ret, vol_norm, 20)
+
+    # 3. Overnight Risk Premia: Intraday gap reflection
+    # Differentiates overnight news reaction from pure noise
+    gap = (o / c_prev.clip(lower=1e-6)) - 1.0
+
+    # 4. Composite Alpha generation
+    # Added Amihud-style liquidity filter (inverse turnover) to exclude erratic volume names
+    liquidity_filter = 1.0 / (turnover + 1e-9)
+    raw_signal = (vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter)
+
+    # 5. Risk-Managed Scaling
+    # Normalize by trailing 60-bar volatility to suppress signal during high-volatility regimes
+    vola_scale = TS_STD(ret, 60) + 1e-9
+    scaled_signal = raw_signal / vola_scale
+
+    # 6. Temporal Smoothing
+    # Maintain 60-day decay to keep turnover stable for the beta-neutral book
+    smoothed = DECAYLINEAR(scaled_signal, 60)
+
+    # 7. Final cross-sectional rank for stable beta-neutral projection
     return ZSCORE(RANK(smoothed))
```

