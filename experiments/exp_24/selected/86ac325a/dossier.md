# Фактор `86ac325a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core microstructure inputs: close, open, high, low, vwap, volume, value
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight Gap: Incorporate overnight returns to capture information flow outside trading sessions
    prev_c = c.shift(1)
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Reactive Parkinson Volatility: Use instantaneous daily high-low range as it responds faster to shocks
    # than rolling volatility standard deviations.
    parkinson_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
    
    # 4. Liquidity: Amihud-style liquidity proxy using value/volume impact
    impact = (val / (v + 1e-9))
    
    # Normalize components using ZSCORE to balance their influence in the final product
    z_exec = ZSCORE(exec_pressure)
    z_gap = ZSCORE(gap)
    z_impact = ZSCORE(1.0 / (impact + 1e-4))
    z_vol = ZSCORE(1.0 / (parkinson_vol + 1e-9))
    
    # Combine signals: Multiplication captures the interaction of these microstructure anomalies
    # We use ranked combination to maintain stability and low turnover.
    raw_signal = z_exec * z_gap * z_impact * z_vol
    
    # Final cross-sectional ranking provides a stable long-only book input
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4414 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8618 | она же до штрафа за оборот |
| `rank_ic` | +0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2878 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1465 | RankICIR на окне допуска |
| `sharpe_val` | +0.2769 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5543 | Calmar там же |
| `mdd_val` | +0.3287 | максимальная просадка там же |
| `b2_sharpe` | -0.1292 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0247 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1007 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +168.1478 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5098 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`bc28df45`; inspirations=`f6b662a2`, `752dd0fe`

## Why this mutation
The model refines the microstructure signal by incorporating an intraday gap component and a reactive Parkinson-based volatility scaling, and it balances responsiveness with turnover by using normalized ZSCORE components to prioritize high-liquidity, low-impact names. This approach addresses the high collinearity and over-damping issues of the predecessor while maintaining low turnover through better signal calibration.

## Insights used
- [strategy_mutation] (beneficial) (medium): The exec_pressure signal uses VWAP but ignores the intraday gap (Open-Close).
- [volatility_scaling] (fragile) (medium): range_vol uses a 20-day standard deviation of log high/low. This is a lagging volatility measure. Consider coupling with a more reactive Parkinson estimator (un-smoothed) to capture sudden volatility shocks.
- [threshold_tuning] (fragile) (medium): The signal combines three components additively via multiplication. Given the low RankIC (0.0058), the normalization of these components is likely unbalanced. Scale each component via ZSCORE before multiplying.

## Concrete changes from the parent
1. **Integration of an overnight return component (Open-Close gap) into the microstructure signal.** — Adding (open - close_prev_close) / close_prev_close helps diversify the signal away from pure intraday microstructure, capturing information from the overnight period.
2. **Replacement of smoothed range volatility with a reactive Parkinson range estimator.** — Using the high-low range directly instead of a 20-day rolling standard deviation allows the signal to react immediately to sudden intraday volatility shocks.
3. **Normalization of signal components via ZSCORE before multiplication.** — Z-scoring components ensures that signals with different scales contribute equally to the final ranking, preventing one component from dominating due to magnitude differences.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `86ac325a` | 4 | evolved | +1.4414 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5ab777b.py
+++ child/86ac325a.py
@@ -1,13 +1,41 @@
-"""Alpha158 VSUMN60: total volume drop over the absolute total volume move across 60 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI down ratio. Data: volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+import numpy as np
+from helper import RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
-    return TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract core microstructure inputs: close, open, high, low, vwap, volume, value
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # 1. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
+    exec_pressure = (c - vwap) / (c + 1e-9)
+    
+    # 2. Overnight Gap: Incorporate overnight returns to capture information flow outside trading sessions
+    prev_c = c.shift(1)
+    gap = (o - prev_c) / (prev_c + 1e-9)
+    
+    # 3. Reactive Parkinson Volatility: Use instantaneous daily high-low range as it responds faster to shocks
+    # than rolling volatility standard deviations.
+    parkinson_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
+    
+    # 4. Liquidity: Amihud-style liquidity proxy using value/volume impact
+    impact = (val / (v + 1e-9))
+    
+    # Normalize components using ZSCORE to balance their influence in the final product
+    z_exec = ZSCORE(exec_pressure)
+    z_gap = ZSCORE(gap)
+    z_impact = ZSCORE(1.0 / (impact + 1e-4))
+    z_vol = ZSCORE(1.0 / (parkinson_vol + 1e-9))
+    
+    # Combine signals: Multiplication captures the interaction of these microstructure anomalies
+    # We use ranked combination to maintain stability and low turnover.
+    raw_signal = z_exec * z_gap * z_impact * z_vol
+    
+    # Final cross-sectional ranking provides a stable long-only book input
+    return RANK(raw_signal)
```

