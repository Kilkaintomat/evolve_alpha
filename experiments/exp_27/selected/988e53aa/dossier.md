# Фактор `988e53aa` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure: Parkinson Range Volatility
    # Captured as (ln(H/L))^2, normalized for daily dispersion 
    parkinson = (np.log(high / low) ** 2) / (4 * np.log(2))
    vol_adj = TS_MEAN(parkinson, 20).pow(0.5) + 1e-6

    # 2. Liquidity: Amihud Ratio
    # Captures price impact per unit of ruble turnover. Rank-based to avoid outliers.
    amihud = RANK((ret.abs()) / (value + 1e6))
    
    # 3. Alpha Components
    # Overnight Gap relative to recent Parkinson volatility
    gap = (open_p / SHIFT(close, 1)) - 1
    gap_signal = gap / vol_adj
    
    # Price Pressure (Close vs Open) normalized by volatility
    price_pressure = ((close / open_p) - 1) / vol_adj

    # 4. Composite Alpha with Liquidity Penalty
    # Combining pressure and gap, attenuated by liquidity rank
    # Higher amihud rank (less liquid) reduces signal weight
    raw_signal = (gap_signal + price_pressure) * (1.0 - amihud * 0.5)

    # 5. Temporal smoothing (40-bar EMA)
    # Shortened span to improve signal sensitivity and reduce rank-churn
    smoothed = EMA(raw_signal, span=40)

    # 6. Final cross-sectional ranking
    # Standardized output for beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6843 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5301 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9002 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0383 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2815 | RankICIR на окне допуска |
| `sharpe_val` | +1.5189 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2876 | Calmar там же |
| `mdd_val` | +0.2247 | максимальная просадка там же |
| `b2_sharpe` | +3.3014 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6544 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0908 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.6623 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9531 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`8b4c3c51`; explore=`744ab6b8`; inspirations=`6b830db3`, `d3df829f`

## Why this mutation
The program suffers from excessive turnover and insufficient signal sensitivity. By replacing the static volatility adjustment with a rank-based Amihud liquidity filter and aligning the signal decay to quarterly cycles, I expect to improve the recency-weighted Martin ratio by reducing turnover-induced decay.

## Insights used
- The factor_autocorr_raw of 0.981 is too high, leading to excessive turnover-driven penalties (31.2 annual). Shorten the EMA span from 120 to 40 to increase sensitivity and lower rank churn.
- The model ignores volatility structure. Incorporate Parkinson or Garman-Klass volatility instead of simple TS_STD to better isolate true price range information from overnight noise.
- The factor lacks liquidity-conditional logic. Adding an Amihud-like liquidity penalty (e.g., TS_MEAN(abs(ret)/value, 20)) would help suppress trading in illiquid names that inflate turnover costs.

## Concrete changes from the parent
1. **Implemented rank-based liquidity filtering using the Amihud ratio.** — Amihud captures price impact per ruble of turnover. Using a rank-based filter makes the signal robust to liquidity outliers, reducing churn in illiquid names which directly improves the turnover regularizer.
2. **Switched from simple TS_STD to Parkinson range-based volatility.** — Parkinson volatility uses high and low prices to capture intra-day dispersion more precisely than close-to-close returns, providing a cleaner volatility adjustment for the signal components.
3. **Adjusted temporal smoothing horizon (EMA span) from 120 to 40.** — A shorter EMA span increases responsiveness to recent price trends, aligning the signal's information horizon with the observed decay while lowering rank-churn, which is a major contributor to the current performance penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `988e53aa` | 12 | evolved | -1.6843 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8b4c3c51.py
+++ child/988e53aa.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN
+from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for daily calculations
@@ -9,27 +9,34 @@
     open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     value = panel['value'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # 1. Price Pressure: Intraday trend strength
-    # Using return directionality captures intraday conviction
-    price_pressure = (close / open_p) - 1
+    # 1. Microstructure: Parkinson Range Volatility
+    # Captured as (ln(H/L))^2, normalized for daily dispersion 
+    parkinson = (np.log(high / low) ** 2) / (4 * np.log(2))
+    vol_adj = TS_MEAN(parkinson, 20).pow(0.5) + 1e-6
 
-    # 2. Liquidity Adjustment: Amihud ratio (abs(ret) / value)
-    # Captures significant price impacts per ruble of turnover
-    amihud = (ret.abs()) / (value + 1e6)
-    liquidity_shock = 1.0 / (amihud.rolling(20).mean() + 1e-9)
+    # 2. Liquidity: Amihud Ratio
+    # Captures price impact per unit of ruble turnover. Rank-based to avoid outliers.
+    amihud = RANK((ret.abs()) / (value + 1e6))
+    
+    # 3. Alpha Components
+    # Overnight Gap relative to recent Parkinson volatility
+    gap = (open_p / SHIFT(close, 1)) - 1
+    gap_signal = gap / vol_adj
+    
+    # Price Pressure (Close vs Open) normalized by volatility
+    price_pressure = ((close / open_p) - 1) / vol_adj
 
-    # 3. Path Quality: Trailing return-to-volatility
-    # Favors consistent trends over volatile noise
-    trend_quality = TS_MEAN(ret, 126) / (TS_STD(ret, 126) + 1e-9)
+    # 4. Composite Alpha with Liquidity Penalty
+    # Combining pressure and gap, attenuated by liquidity rank
+    # Higher amihud rank (less liquid) reduces signal weight
+    raw_signal = (gap_signal + price_pressure) * (1.0 - amihud * 0.5)
 
-    # 4. Composite Alpha Construction
-    # Interaction of pressure, liquidity, and quality
-    raw_signal = price_pressure * liquidity_shock * trend_quality
-
-    # 5. Temporal smoothing (120-bar EMA)
-    # Longer window reduces churn-induced turnover penalties
-    smoothed = EMA(raw_signal, span=120)
+    # 5. Temporal smoothing (40-bar EMA)
+    # Shortened span to improve signal sensitivity and reduce rank-churn
+    smoothed = EMA(raw_signal, span=40)
 
     # 6. Final cross-sectional ranking
     # Standardized output for beta-neutral projection
```

