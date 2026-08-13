# Фактор `0575934a` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Parkinson range as a robust volatility proxy to scale signal intensity
    # Parkinson range is less sensitive to outliers than standard deviation
    parkinson_vol = np.log(h / l) ** 2 / (4 * np.log(2))
    
    # Capture liquidity-weighted price trends over a 20-bar horizon
    # This targets information diffusion speed rather than raw price persistence
    price_diff = c - SHIFT(c, 20)
    signal_raw = price_diff * v
    
    # Normalize by volatility to ensure signal stability in high-variance regimes
    # Using a 20-bar rolling window to ensure structural consistency
    vol_scaled = signal_raw / (TS_STD(parkinson_vol, 20) + 1e-9)
    
    # Apply DECAYLINEAR to smooth the signal over time, reducing turnover
    # This targets the high signal turnover found in previous iterations
    smoothed_signal = DECAYLINEAR(vol_scaled, 20)
    
    # Final cross-sectional ranking to ensure robust portfolio construction
    # ZSCORE standardizes the output across the cross-section per bar
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3168 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.2552 | она же до штрафа за оборот |
| `rank_ic` | +0.0199 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3137 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2160 | RankICIR на окне допуска |
| `sharpe_val` | +0.9762 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3366 | Calmar там же |
| `mdd_val` | +0.2696 | максимальная просадка там же |
| `b2_sharpe` | +2.8696 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4894 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0551 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.6364 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9784 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9958 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`deddb5cc`; explore=`79e71138`; inspirations=`73af7c4d`, `cffca043`

## Why this mutation
I addressed the observed high signal turnover and style correlation by replacing raw price delta with a microstructure-informed signal, using the Parkinson range for volatility and volume-weighted price trends. I introduced a DecayLinear smoothing mechanism to stabilize the factor ranking and reduce transaction costs, aligning the signal with the objective of persistent, low-churn anomalies.

## Insights used
- [turnover_optimization][rigid][high]
- [mechanism_design][beneficial][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced simple price momentum with a liquidity-weighted volatility-normalized intensity signal; specifically, used (close - SHIFT(close, 20)) multiplied by turnover, normalized by the Parkinson range.** — This switch from raw momentum to a liquidity-adjusted signal targets microstructure frictions, reducing style correlation while capturing information diffusion more robustly than simple price-level changes.
2. **Implemented temporal smoothing using DECAYLINEAR to stabilize the signal ranking.** — Previous iterations suffered from excessive turnover (118.9). Applying a linear decay filter over a 20-bar window smoothes the cross-sectional ranks, directly combating the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0575934a` | 3 | evolved | -2.3168 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `deddb5cc` | 1 | seed | -0.6776 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/deddb5cc.py
+++ child/0575934a.py
@@ -1,11 +1,32 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract basic market data
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+    
+    # Parkinson range as a robust volatility proxy to scale signal intensity
+    # Parkinson range is less sensitive to outliers than standard deviation
+    parkinson_vol = np.log(h / l) ** 2 / (4 * np.log(2))
+    
+    # Capture liquidity-weighted price trends over a 20-bar horizon
+    # This targets information diffusion speed rather than raw price persistence
+    price_diff = c - SHIFT(c, 20)
+    signal_raw = price_diff * v
+    
+    # Normalize by volatility to ensure signal stability in high-variance regimes
+    # Using a 20-bar rolling window to ensure structural consistency
+    vol_scaled = signal_raw / (TS_STD(parkinson_vol, 20) + 1e-9)
+    
+    # Apply DECAYLINEAR to smooth the signal over time, reducing turnover
+    # This targets the high signal turnover found in previous iterations
+    smoothed_signal = DECAYLINEAR(vol_scaled, 20)
+    
+    # Final cross-sectional ranking to ensure robust portfolio construction
+    # ZSCORE standardizes the output across the cross-section per bar
+    return ZSCORE(smoothed_signal)
```

