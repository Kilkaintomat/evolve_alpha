# Фактор `0dcb4302` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Short-term Mean Reversion: 5-day return reversal
    # Captures reflexive price moves that are likely to revert within the next few days
    reversal = -TS_RANK(ret, 5)

    # 2. Daily Information Gap: Overnight price jump
    # Using rank to normalize against cross-sectional volatility
    gap = RANK(open_p / close.shift(1) - 1)

    # 3. Intraday Range Dynamics: Parkinson-style volatility proxy
    # Captures intraday exhaustion/volatility risk independent of session returns
    daily_range = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_exhaust = RANK(daily_range.rolling(10).mean())

    # 4. Composite signal formulation
    # Combining reversal, gap, and volatility components with a lower weight on volatility
    # to ensure the signal remains centered on return anomaly identification
    raw_signal = reversal + gap - (0.5 * vol_exhaust)

    # 5. Temporal Adaptation: 15-bar decay window
    # Significantly shorter than the previous 60-bar window to reduce persistence
    # and improve the factor's ability to adapt to regime shifts.
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Return the ranked cross-section for stable beta-neutral projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.8028 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.6415 | она же до штрафа за оборот |
| `rank_ic` | +0.0213 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1516 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2403 | RankICIR на окне допуска |
| `sharpe_val` | +0.5356 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8274 | Calmar там же |
| `mdd_val` | +0.2863 | максимальная просадка там же |
| `b2_sharpe` | +0.5722 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0821 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.5464 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9468 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9954 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`acd4a731`; explore=`1a71c15c`; inspirations=`775f0ce7`, `70e7d9ce`

## Why this mutation
The current signal is too persistent (autocorr 0.997), causing high turnover penalty and slow adaptation. I am introducing a more responsive mechanism that combines daily return reversal (mean reversion) with a volatility-weighted pressure signal, replacing the sluggish DECAYLINEAR(60) with a shorter, more adaptive structure.

## Insights used
- strategy_mutation[[beneficial]][high]: Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- strategy_mutation[[beneficial]][high]: The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.

## Concrete changes from the parent
1. **Replaced the sluggish 60-bar decay window with a 15-bar window and integrated a short-term reversal factor.** — Reducing the decay window makes the strategy more responsive to recent price changes, which is necessary to lower the extreme autocorrelation (0.997) and capture short-term mean reversion alpha.
2. **Integrated a 5-day return rank reversal component.** — Short-term mean reversion is a powerful anomaly in MOEX; combining this with microstructure pressure helps differentiate between alpha and noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0dcb4302` | 20 | evolved | -4.8028 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/acd4a731.py
+++ child/0dcb4302.py
@@ -1,24 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR
+from helper import RANK, DECAYLINEAR, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack pricing primitives for vectorised operations
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    range_ = h - l + 1e-12
-    
-    # 1. Microstructure: Normalized upper wick distance
-    # Captures intraday sell-side pressure via wick-to-range ratio
-    wick_dist = (h - np.maximum(o, c)) / range_
-    
-    # 2. Temporal stability: Apply long-window smoothing
-    # Reduces sensitivity to daily microstructure noise and turnover
-    smoothed = DECAYLINEAR(wick_dist, 90)
-    
-    # 3. Cross-sectional transformation
-    # ZSCORE forces the output into a stable range for downstream book projection
-    return ZSCORE(RANK(smoothed))+    # Unpack primitives for signal construction
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Short-term Mean Reversion: 5-day return reversal
+    # Captures reflexive price moves that are likely to revert within the next few days
+    reversal = -TS_RANK(ret, 5)
+
+    # 2. Daily Information Gap: Overnight price jump
+    # Using rank to normalize against cross-sectional volatility
+    gap = RANK(open_p / close.shift(1) - 1)
+
+    # 3. Intraday Range Dynamics: Parkinson-style volatility proxy
+    # Captures intraday exhaustion/volatility risk independent of session returns
+    daily_range = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
+    vol_exhaust = RANK(daily_range.rolling(10).mean())
+
+    # 4. Composite signal formulation
+    # Combining reversal, gap, and volatility components with a lower weight on volatility
+    # to ensure the signal remains centered on return anomaly identification
+    raw_signal = reversal + gap - (0.5 * vol_exhaust)
+
+    # 5. Temporal Adaptation: 15-bar decay window
+    # Significantly shorter than the previous 60-bar window to reduce persistence
+    # and improve the factor's ability to adapt to regime shifts.
+    smoothed = DECAYLINEAR(raw_signal, 15)
+
+    # Return the ranked cross-section for stable beta-neutral projection
+    return RANK(smoothed)
```

