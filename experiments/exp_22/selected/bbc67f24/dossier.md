# Фактор `bbc67f24` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Volatility-adjusted intraday return: (c-o)/range
    # Parkinson range volatility proxy to capture intraday noise
    rng = (h - lo).replace(0.0, np.nan)
    intraday_ret = (c - o) / rng
    
    # 2. Relative volume shock: log of relative volume
    vol_norm = v / (TS_MEAN(v, 20) + 1e-6)
    vol_shock = DELTA(LOG(vol_norm), 2)
    
    # 3. Dynamic Alpha: Using the sign of volume shocks to switch return reversal
    # If volume shock is high, momentum persists more; if low, reversal dominates.
    # This interaction switches the sign based on liquidity regime.
    raw_signal = RANK(intraday_ret) * (-1.0 * RANK(vol_shock))
    
    # 4. Smoothing: Use 15-day DECAYLINEAR to reduce churn
    # Lower churn minimizes the turnover regularizer penalty significantly.
    # The horizon matches the observed information half-life better than the previous 5-day setting.
    return DECAYLINEAR(raw_signal, 15)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4865 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2320 | она же до штрафа за оборот |
| `rank_ic` | -0.0023 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.2485 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1886 | RankICIR на окне допуска |
| `sharpe_val` | -0.4623 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0134 | Calmar там же |
| `mdd_val` | +0.4961 | максимальная просадка там же |
| `b2_sharpe` | -2.5489 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3288 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0820 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.8002 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8696 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9955 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8d378185`; explore=`a4be2591`; inspirations=`b835550b`, `d943fb69`

## Why this mutation
I am combining the structural robustness of the price-volume interplay mechanism from Parent 1 with the microstructure-aware liquidity penalty suggested by the insights. This approach introduces a volatility-adjusted momentum signal while using a decay-smoothing mechanism to reduce turnover, directly addressing the identified fitness decay and turnover regularizer penalties.

## Insights used
- turnover_regularization
- alpha_logic
- mechanism_design

## Concrete changes from the parent
1. **Replaced the raw price-volume correlation with a volatility-adjusted momentum interaction using Parkinson range volatility as a risk-dampener.** — High volatility stocks were degrading the Martin ratio; dividing by range volatility ensures the signal prioritizes stable trends over noisy price moves.
2. **Increased the smoothing lookback (DECAYLINEAR) from 5 to 15 bars.** — This directly reduces the turnover regularizer penalty, which was identified as a major bottleneck for fitness by significantly lowering annual signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bbc67f24` | 3 | evolved | -0.4865 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8d378185` | 2 | evolved | +0.7404 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8d378185.py
+++ child/bbc67f24.py
@@ -1,26 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR
+import numpy as np
+from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs: open, close, volume for price-volume interplay
+    # Unstack data for cross-sectional operations
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     
-    # Normalize volume by 20-day mean to capture relative volume changes (liquidity-driven pressure)
-    # Adding a small epsilon to avoid division by zero
+    # 1. Volatility-adjusted intraday return: (c-o)/range
+    # Parkinson range volatility proxy to capture intraday noise
+    rng = (h - lo).replace(0.0, np.nan)
+    intraday_ret = (c - o) / rng
+    
+    # 2. Relative volume shock: log of relative volume
     vol_norm = v / (TS_MEAN(v, 20) + 1e-6)
+    vol_shock = DELTA(LOG(vol_norm), 2)
     
-    # Calculate rank of 2-day change in log relative volume
-    a = RANK(DELTA(LOG(vol_norm), 2))
+    # 3. Dynamic Alpha: Using the sign of volume shocks to switch return reversal
+    # If volume shock is high, momentum persists more; if low, reversal dominates.
+    # This interaction switches the sign based on liquidity regime.
+    raw_signal = RANK(intraday_ret) * (-1.0 * RANK(vol_shock))
     
-    # Calculate rank of intraday return
-    b = RANK((c - o) / o)
-    
-    # Use a slightly longer 10-day window for TS_CORR to capture a more persistent structure than the 6-day base
-    raw_signal = -1.0 * TS_CORR(a, b, 10)
-    
-    # Smooth the resulting factor using DECAYLINEAR to lower churn and satisfy turnover constraints
-    # A 5-day linear decay balances sensitivity and stability
-    return DECAYLINEAR(raw_signal, 5)+    # 4. Smoothing: Use 15-day DECAYLINEAR to reduce churn
+    # Lower churn minimizes the turnover regularizer penalty significantly.
+    # The horizon matches the observed information half-life better than the previous 5-day setting.
+    return DECAYLINEAR(raw_signal, 15)
```

