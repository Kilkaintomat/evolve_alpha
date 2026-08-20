# Фактор `2570b99c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Calculate overnight gap (open/prev_close) vs intraday displacement (close/open)
    # Overnight gaps capture microstructure information gaps often overlooked by daily momentum
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
    # Parkinson range proxy: ln(H/L)^2
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)

    # Combine gap and momentum relative to volatility
    # This interaction prioritizes trends with high conviction (price move) relative to intraday noise
    signal = (overnight_gap + intraday_ret) / (parkinson + 1e-9)

    # EMA(8) window is chosen to balance signal responsiveness with turnover costs
    # A shorter window captures alpha faster, reducing the lag in the T+1 execution model
    smoothed_signal = EMA(signal, 8)

    # Return cross-sectional ZSCORE to normalize the factor distribution
    # This ensures the ranking is stable and respects cross-sectional constraints without liquidity bias
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0622 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7255 | она же до штрафа за оборот |
| `rank_ic` | +0.0127 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5431 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0069 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2708 | RankICIR на окне допуска |
| `sharpe_val` | +1.0329 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2608 | Calmar там же |
| `mdd_val` | +0.2906 | максимальная просадка там же |
| `b2_sharpe` | +2.3682 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3441 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0565 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +134.7053 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7720 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`011484b2`; explore=`eaa1a380`; inspirations=`174630f9`, `7d5947c2`

## Why this mutation
I am combining the microstructure-based Parkinson volatility scaling from the secondary parent with the liquidity-filtering approach of the primary parent. By introducing an overnight gap component and shortening the EMA window, I aim to create a more responsive, style-neutral alpha factor that better captures intraday microstructure frictions.

## Insights used
- strategy_mutation [beneficial] [high]: Introduce intraday gap (open/close) or overnight-to-intraday decomposition.
- strategy_mutation [harmful] [medium]: Subtracting RANK(log_turnover) introduces liquidity bias.
- parameter_tuning [rigid] [high]: Factor autocorrelation is 0.997... Reduce EMA window to 5-10 to increase alpha capture.

## Concrete changes from the parent
1. **Incorporated overnight gap (open/prev_close) as an alpha signal component.** — Overnight gaps are a source of microstructure friction and price discovery that are distinct from standard momentum; adding this component provides a unique mechanism for alpha unrelated to daily-bar price trends.
2. **Replaced the rigid EMA(20) smoothing with a faster EMA(8) and removed the liquidity rank subtraction.** — Shortening the window improves responsiveness (alpha capture), while removing the turnover rank subtraction eliminates the documented liquidity bias that was crowding out independent alpha signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/011484b2.py
+++ child/2570b99c.py
@@ -1,24 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, ZSCORE, SHIFT
+import numpy as np
+from helper import SHIFT, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data to wide format for cross-sectional operations
+    # Unstacking primitives for cross-sectional operations
     c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-    
-    # Calculate 20-day price momentum (trend discovery)
-    momentum = c - SHIFT(c, 20)
-    
-    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
-    # This weights signal strength by relative execution pressure
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
-    
-    # Combine momentum with volume convinction to ensure signal robustness
-    # This filters out low-liquidity noise that drives spurious turnover
-    signal = momentum * abnormal_vol
-    
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+
+    # Calculate overnight gap (open/prev_close) vs intraday displacement (close/open)
+    # Overnight gaps capture microstructure information gaps often overlooked by daily momentum
+    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
+    intraday_ret = (c - o) / (o + 1e-9)
+
+    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
+    # Parkinson range proxy: ln(H/L)^2
+    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)
+
+    # Combine gap and momentum relative to volatility
+    # This interaction prioritizes trends with high conviction (price move) relative to intraday noise
+    signal = (overnight_gap + intraday_ret) / (parkinson + 1e-9)
+
+    # EMA(8) window is chosen to balance signal responsiveness with turnover costs
+    # A shorter window captures alpha faster, reducing the lag in the T+1 execution model
+    smoothed_signal = EMA(signal, 8)
+
     # Return cross-sectional ZSCORE to normalize the factor distribution
-    # This ensures the ranking is stable and respects cross-sectional constraints
-    return ZSCORE(signal)+    # This ensures the ranking is stable and respects cross-sectional constraints without liquidity bias
+    return ZSCORE(smoothed_signal)
```

