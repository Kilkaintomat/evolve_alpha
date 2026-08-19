# Фактор `afa07cbd` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    pc = SHIFT(c, 1)
    
    # 1. Capture overnight gap: distinct structural liquidity anomaly
    # Reversing the overnight gap is a known short-term reversal mechanism
    overnight_gap = (o - pc) / pc
    
    # 2. Capture price-volume interaction: turnover-weighted reversal
    # Prioritize reversal where volume is high, indicating price-discovery pressure
    # Use 10-bar window to reduce signal lag compared to 60-bar MIN
    price_change = (c / pc) - 1
    volume_rank = RANK(v.rolling(10).median())
    vol_weighted_reversal = -1 * price_change * volume_rank
    
    # 3. Combine components
    # Blend gap reversal and price-volume pressure to capture broader microstructure
    raw_alpha = -0.4 * overnight_gap + 0.6 * vol_weighted_reversal
    
    # 4. Smoothing: reduce to 10 bars to improve RankIC/recency without excessive churning
    # This balances the turnover regularizer penalty with the need for alpha decay
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 5. Final cross-sectional normalization ensures the ranking is stable for the long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9717 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0868 | она же до штрафа за оборот |
| `rank_ic` | +0.0209 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +16.9187 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2401 | RankICIR на окне допуска |
| `sharpe_val` | +0.1710 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0240 | Calmar там же |
| `mdd_val` | +0.4917 | максимальная просадка там же |
| `b2_sharpe` | -2.6880 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6595 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0052 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1223.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8088 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8628 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`b3a86318`; inspirations=`88a25a35`, `64c94fd4`

## Why this mutation
This mutation targets the low RankIC and high autocorrelation issues by replacing the sluggish 60-bar TS_MIN with a more responsive 10-bar price-volume interaction, and incorporates an overnight gap component to improve signal diversity. By shifting from a static volatility normalization to a rolling rank-based liquidity filter, we reduce sensitivity to outliers while maintaining the structural integrity of the reversal mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced slow 60-bar lookbacks with 10-bar price-volume interactions and added an overnight gap component to the reversal signal.** — High autocorrelation and low RankIC indicated that the signal was too slow to capture meaningful reversal; shortening the lookback window improves responsiveness while the gap component adds a distinct, non-correlated alpha driver.
2. **Replaced Parkinson volatility normalization with a rolling cross-sectional rank-based filter for volume-weighted liquidity.** — Static rolling mean normalization for volatility was too rigid; switching to a cross-sectional rank-based filter prevents outlier price spikes from dominating the ranking and improves robustness against regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `afa07cbd` | 5 | evolved | -0.9717 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3d70a220.py
+++ child/afa07cbd.py
@@ -1,34 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT
+from helper import ZSCORE, DECAYLINEAR, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and liquidity metrics into wide format
+    # Unstack data to wide format
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    pc = SHIFT(c, 1)
     
-    # Calculate components of reversal: overnight gap and intraday pressure
-    # Overnight gap reversal: high gap often leads to mean reversion
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday pressure: distance from VWAP (liquidity friction proxy)
-    intraday_pressure = (c / v) - 1
+    # 1. Capture overnight gap: distinct structural liquidity anomaly
+    # Reversing the overnight gap is a known short-term reversal mechanism
+    overnight_gap = (o - pc) / pc
     
-    # Base reversal signal
-    raw_alpha = - (overnight_ret + intraday_pressure)
+    # 2. Capture price-volume interaction: turnover-weighted reversal
+    # Prioritize reversal where volume is high, indicating price-discovery pressure
+    # Use 10-bar window to reduce signal lag compared to 60-bar MIN
+    price_change = (c / pc) - 1
+    volume_rank = RANK(v.rolling(10).median())
+    vol_weighted_reversal = -1 * price_change * volume_rank
     
-    # Amihud-style liquidity conditioning: 
-    # We scale by (abs(ret) / value) to prioritize reversal in names where 
-    # price moves are not supported by high ruble turnover (price discovery noise).
-    # Replacing 0 with small constant to avoid division errors.
-    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
-    conditioned_alpha = raw_alpha * liquidity_filter
+    # 3. Combine components
+    # Blend gap reversal and price-volume pressure to capture broader microstructure
+    raw_alpha = -0.4 * overnight_gap + 0.6 * vol_weighted_reversal
     
-    # Smoothing with a longer decay (60 bars) to curb signal turnover 
-    # and improve information decay horizon (from 2.3 bars to higher).
-    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
+    # 4. Smoothing: reduce to 10 bars to improve RankIC/recency without excessive churning
+    # This balances the turnover regularizer penalty with the need for alpha decay
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
     
-    # Cross-sectional normalization to ensure stable ranking across names
+    # 5. Final cross-sectional normalization ensures the ranking is stable for the long-only book
     return ZSCORE(smoothed_alpha)
```

