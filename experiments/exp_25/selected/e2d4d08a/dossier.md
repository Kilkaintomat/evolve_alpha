# Фактор `e2d4d08a` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Intraday microstructure pressure: divergence from the volume-weighted average
    # This captures short-term mean-reversion or momentum in execution flow
    pressure = (close / vwap) - 1.0
    
    # Normalize pressure by rolling volatility to ensure signal stability in different regimes
    # 20-day window provides a robust baseline for recent volatility
    vol = TS_STD(pressure, 20)
    norm_pressure = pressure / (vol + 1e-9)
    
    # Apply EMA smoothing to the signal to filter out high-frequency noise
    # This directly addresses the excessive turnover identified in the lineage
    smoothed_signal = EMA(norm_pressure, 10)
    
    # Final cross-sectional ranking defines the long-only strategy
    # ZSCORE ensures stable input distribution for the ranking engine
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.7369 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.4658 | она же до штрафа за оборот |
| `rank_ic` | +0.0008 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7754 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1699 | RankICIR на окне допуска |
| `sharpe_val` | +0.5779 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6913 | Calmar там же |
| `mdd_val` | +0.3741 | максимальная просадка там же |
| `b2_sharpe` | +1.7162 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2782 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0480 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +108.4435 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8314 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`b0bd85d0`; explore=`1c9447fc`; inspirations=`13fd886f`, `435ad55b`

## Why this mutation
I am combining the microstructure pressure signal from Parent 2 with the volatility-normalization and turnover-smoothing strategies identified as beneficial in the insights. By normalizing the VWAP pressure by a rolling volatility measure and adding EMA smoothing, I expect to dampen the excessive signal turnover identified in the lineage while maintaining unique alpha capture.

## Insights used
- [turnover_optimization][harmful][medium]
- [mechanism_diversification][fragile][high]
- [turnover_regularization][beneficial][high]

## Concrete changes from the parent
1. **Incorporated a volatility-normalized price-pressure signal.** — Normalizing the pressure (Close/VWAP - 1) by rolling volatility (TS_STD) scales the signal across regimes and reduces the influence of extreme price movements, which is key for stability.
2. **Applied EMA smoothing to the final alpha factor.** — Applying a 10-day EMA to the signal before ranking reduces daily rank volatility and transaction costs, directly addressing the high turnover penalty observed in previous iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e2d4d08a` | 3 | evolved | -1.7369 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b0bd85d0.py
+++ child/e2d4d08a.py
@@ -1,13 +1,26 @@
-"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+import numpy as np
+from helper import RANK, EMA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100+    # Unstacking primitives for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Intraday microstructure pressure: divergence from the volume-weighted average
+    # This captures short-term mean-reversion or momentum in execution flow
+    pressure = (close / vwap) - 1.0
+    
+    # Normalize pressure by rolling volatility to ensure signal stability in different regimes
+    # 20-day window provides a robust baseline for recent volatility
+    vol = TS_STD(pressure, 20)
+    norm_pressure = pressure / (vol + 1e-9)
+    
+    # Apply EMA smoothing to the signal to filter out high-frequency noise
+    # This directly addresses the excessive turnover identified in the lineage
+    smoothed_signal = EMA(norm_pressure, 10)
+    
+    # Final cross-sectional ranking defines the long-only strategy
+    # ZSCORE ensures stable input distribution for the ranking engine
+    return RANK(ZSCORE(smoothed_signal))
```

