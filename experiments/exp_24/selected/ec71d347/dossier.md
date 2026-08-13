# Фактор `ec71d347` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, EMA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and ensure they are cross-sectionally aligned
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate intraday price pressure: (Close-Low) - (High-Close) / (High-Low)
    # This captures the direction of price movement relative to the daily range
    rng = (h - lo).replace(0.0, np.nan)
    price_pressure = ((c - lo) - (h - c)) / rng
    
    # Normalize volume by its trailing 20-day average to create a relative liquidity factor
    # This prevents spikes in volume from creating excessive outliers
    v_norm = v / SMA_CN(v, 20, 1)
    
    # Combine pressure with relative volume and scale cross-sectionally
    # We use rank to ensure the signal is robust to outliers in volatility
    raw_signal = RANK(price_pressure * v_norm)
    
    # Apply EMA smoothing to reduce signal turnover and improve persistence
    # This forces the factor to be more stable over time, reducing transaction costs
    smoothed_signal = EMA(raw_signal, 20)
    
    # Return the scaled signal for cross-sectional ranking
    return SCALE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6234 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8275 | она же до штрафа за оборот |
| `rank_ic` | +0.0085 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4411 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2495 | RankICIR на окне допуска |
| `sharpe_val` | +0.9334 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9846 | Calmar там же |
| `mdd_val` | +0.3597 | максимальная просадка там же |
| `b2_sharpe` | +1.3477 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2140 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0605 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.6549 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9182 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`13b112e6`; inspirations=`387ab1af`, `f7f7e417`

## Why this mutation
This factor synthesizes the volume-weighted intraday price pressure mechanism from Parent 2 with the robust smoothing and liquidity-normalization techniques recommended by the insights. By replacing raw price ranges with volume-weighted liquidity dynamics and introducing an EMA filter, we address the high turnover and decay issues observed in the lineage.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The volume-weighted intraday price pressure ((((c-lo)-(h-c))/rng)*v) is clever but noisy. Filter this with volume-weighted moving averages or use relative volume (volume/SMA(volume, 20)) to normalize liquidity shocks.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator using relative liquidity normalization.** — Normalizing volume by its own SMA prevents high-liquidity days from disproportionately skewing the signal, reducing sensitivity to noise while maintaining the core predictive mechanic discovered in Parent 2.
2. **Added EMA smoothing operator to the factor output.** — Applying exponential smoothing significantly reduces the turnover regularizer penalty by increasing signal persistence and lowering the daily churn rate, which addresses the turnover issues found in both parents.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ec71d347` | 2 | evolved | +1.6234 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9739acdd.py
+++ child/ec71d347.py
@@ -1,12 +1,31 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import RANK, SCALE, EMA, SMA_CN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extract inputs and ensure they are cross-sectionally aligned
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # Calculate intraday price pressure: (Close-Low) - (High-Close) / (High-Low)
+    # This captures the direction of price movement relative to the daily range
+    rng = (h - lo).replace(0.0, np.nan)
+    price_pressure = ((c - lo) - (h - c)) / rng
+    
+    # Normalize volume by its trailing 20-day average to create a relative liquidity factor
+    # This prevents spikes in volume from creating excessive outliers
+    v_norm = v / SMA_CN(v, 20, 1)
+    
+    # Combine pressure with relative volume and scale cross-sectionally
+    # We use rank to ensure the signal is robust to outliers in volatility
+    raw_signal = RANK(price_pressure * v_norm)
+    
+    # Apply EMA smoothing to reduce signal turnover and improve persistence
+    # This forces the factor to be more stable over time, reducing transaction costs
+    smoothed_signal = EMA(raw_signal, 20)
+    
+    # Return the scaled signal for cross-sectional ranking
+    return SCALE(smoothed_signal)
```

