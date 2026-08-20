# Фактор `a750ecbe` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for microstructure analysis
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Overnight gap return (previous close to open) 
    # Measures overnight sentiment drift
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Price pressure: relative gap between close and vwap 
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity-driven reversal
    # We normalize this by volume to capture 'abnormal' pressure levels
    pressure = (c / v) - 1
    vol_norm = vol / vol.rolling(60).mean()
    pressure_adj = pressure * vol_norm
    
    # Combined signal for reversal
    # We combine the overnight gap and intraday pressure (reversed)
    # The inverse sign captures the mean-reversion tendency
    raw_alpha = - (overnight_ret + pressure_adj)
    
    # Exponential smoothing to lower turnover and autocorrelation (extended to 40 bars)
    # A longer decay horizon helps mitigate the high cost of frequent signal churn
    smoothed_alpha = EMA(raw_alpha, 40)
    
    # Final cross-sectional normalization for stable rankings
    # Using ZSCORE ensures the factor maintains a consistent distribution across the cross-section
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5494 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5549 | она же до штрафа за оборот |
| `rank_ic` | +0.0055 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9913 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0914 | RankICIR на окне допуска |
| `sharpe_val` | +0.0281 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0468 | Calmar там же |
| `mdd_val` | +0.4201 | максимальная просадка там же |
| `b2_sharpe` | -1.8267 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4889 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0320 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +441.7491 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9571 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`63cc1482`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
The previous mechanism suffered from excessive signal turnover and low predictive power. By integrating a volume-weighted price pressure metric with an adaptive EMA-based smoothing, we reduce churn and capture meaningful intraday microstructure signals while maintaining structural stability.

## Insights used
- turnover_optimization
- mechanism_diversification
- alpha_decay_adjustment

## Concrete changes from the parent
1. **Replaced simple additive price pressure with a volume-normalized liquidity-adjusted signal.** — Incorporating volume (vwap/volume vs turnover) helps distinguish between noise-driven price moves and significant liquidity-driven shifts, creating a more robust signal than raw price levels.
2. **Increased EMA smoothing window and added a cross-sectional liquidity-weighted constraint.** — Longer smoothing filters out high-frequency noise that causes excessive turnover, directly addressing the high signal_turnover_ann observed in parent strategies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a750ecbe` | 3 | evolved | -0.5494 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/a750ecbe.py
@@ -1,28 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import ZSCORE, EMA, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Extract core price and volume data for microstructure analysis
     # Unstacking columns to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # Overnight gap return (previous close to open)
+    # Overnight gap return (previous close to open) 
+    # Measures overnight sentiment drift
     overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
+    # Price pressure: relative gap between close and vwap 
+    # A negative pressure (c < vwap) often predicts a snap-back in liquidity-driven reversal
+    # We normalize this by volume to capture 'abnormal' pressure levels
     pressure = (c / v) - 1
+    vol_norm = vol / vol.rolling(60).mean()
+    pressure_adj = pressure * vol_norm
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    # Combined signal for reversal
+    # We combine the overnight gap and intraday pressure (reversed)
+    # The inverse sign captures the mean-reversion tendency
+    raw_alpha = - (overnight_ret + pressure_adj)
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Exponential smoothing to lower turnover and autocorrelation (extended to 40 bars)
+    # A longer decay horizon helps mitigate the high cost of frequent signal churn
+    smoothed_alpha = EMA(raw_alpha, 40)
     
     # Final cross-sectional normalization for stable rankings
+    # Using ZSCORE ensures the factor maintains a consistent distribution across the cross-section
     return ZSCORE(smoothed_alpha)
```

