# Фактор `be2ca774` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # adj_close is preferred for return calculations; value for liquidity adjustment
    close = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    
    # Path Quality: 20-day liquidity-adjusted momentum
    # Dividng by value acts as a proxy for Amihud illiquidity impact 
    # to capture microstructure-sensitive trends.
    mom = (close - SHIFT(close, 20)) / val
    
    # Normalize the cross-section to remove cross-sectional outliers.
    norm_mom = ZSCORE(mom)
    
    # Volatility Scaling: scale signal by its rolling 20-period volatility.
    # This addresses the regime-dependency of the strategy (Martin ratio improvement).
    vol = TS_STD(ret, 20).replace(0.0, 1e-6)
    scaled_mom = norm_mom / vol
    
    # Smoothing: 20-day EMA to increase signal persistence and decrease turnover.
    # High autocorrelation (>0.9) targets lower transaction costs.
    smoothed_factor = EMA(scaled_mom, 20)
    
    # Return the wide cross-sectional factor (begin x secid).
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2129 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2775 | она же до штрафа за оборот |
| `rank_ic` | +0.0128 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8231 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1387 | RankICIR на окне допуска |
| `sharpe_val` | +0.5709 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8015 | Calmar там же |
| `mdd_val` | +0.3111 | максимальная просадка там же |
| `b2_sharpe` | +0.7755 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1008 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0651 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.8196 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9834 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`188b2ee3`; explore=`5c85d09f`; inspirations=`0d8f5832`, `457cf0db`

## Why this mutation
This model blends the liquidity-aware momentum from the high-fitness parent with microstructure-based path quality signals to reduce style crowding and improve consistency. By integrating Amihud-like turnover sensitivity and volatility scaling, we aim to improve the poor Martin ratio and reduce style correlation while maintaining the strong RankIC performance observed in the parent lineage.

## Insights used
- The momentum signal (c-shift(c,10))/val is a standard momentum variant. Style correlation is high (0.744); mutation should incorporate microstructure signals like Amihud or Corwin-Schultz to reduce style crowding.
- Signal turnover (49.3) is too high, causing a 0.123 penalty. Increase EMA smoothing lag from 5 to 20 or use a more persistent liquidity-adjusted decay to lower turnover.
- Martin recency is poor (-3.529), indicating inconsistent performance across regimes. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to handle market regime shifts.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact measure by normalizing price changes by ruble turnover; specifically modified the momentum component to use (adj_close - SHIFT(adj_close, 20)) / value.** — This replaces the simple 10-day price momentum with a liquidity-adjusted trend, reducing style correlation by accounting for the ruble-volume cost of the price move.
2. **Increased the EMA smoothing horizon from 5 to 20 days and applied volatility scaling using the rolling standard deviation of daily returns.** — Increasing the EMA window lowers signal turnover, reducing the turnover penalty. Dividing by TS_STD scales the factor by recent realized volatility, helping to stabilize performance across different market regimes and improving the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `be2ca774` | 3 | evolved | +1.2129 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/188b2ee3.py
+++ child/be2ca774.py
@@ -1,25 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, SHIFT, ZSCORE
+from helper import EMA, SHIFT, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6) # Ensure no division by zero
+    # Unstack data for cross-sectional processing
+    # adj_close is preferred for return calculations; value for liquidity adjustment
+    close = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     
-    # Calculate raw momentum over a 10-day window
-    # Momentum is scaled by trading value to adjust for liquidity (price impact proxy)
-    mom = (c - SHIFT(c, 10)) / val
+    # Path Quality: 20-day liquidity-adjusted momentum
+    # Dividng by value acts as a proxy for Amihud illiquidity impact 
+    # to capture microstructure-sensitive trends.
+    mom = (close - SHIFT(close, 20)) / val
     
-    # Normalize the factor cross-sectionally to handle outliers and regime changes
-    # ZSCORE improves the robustness of the rank-based fitness metric
+    # Normalize the cross-section to remove cross-sectional outliers.
     norm_mom = ZSCORE(mom)
     
-    # Apply exponential moving average to smooth the signal and reduce turnover
-    # Decay of 0.9 preserves a memory of the previous signal while updating for new information
-    smoothed_factor = EMA(norm_mom, 5)
+    # Volatility Scaling: scale signal by its rolling 20-period volatility.
+    # This addresses the regime-dependency of the strategy (Martin ratio improvement).
+    vol = TS_STD(ret, 20).replace(0.0, 1e-6)
+    scaled_mom = norm_mom / vol
     
-    # Final cross-sectional ranking ensures we focus on relative performance
-    # Returning the final wide factor (begin x secid)
+    # Smoothing: 20-day EMA to increase signal persistence and decrease turnover.
+    # High autocorrelation (>0.9) targets lower transaction costs.
+    smoothed_factor = EMA(scaled_mom, 20)
+    
+    # Return the wide cross-sectional factor (begin x secid).
     return smoothed_factor
```

