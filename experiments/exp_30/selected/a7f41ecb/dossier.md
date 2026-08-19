# Фактор `a7f41ecb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # These capture microstructure inefficiencies that revert over time
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal combined with liquidity weighting
    # Filtering by ret/value prioritizes reversal in low-volume, noisy price moves
    raw_alpha = - (overnight_ret + intraday_pressure)
    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
    
    # Parkinson Volatility conditioning
    # High range vol indicates regime instability; penalize signals here to maintain robustness
    parkinson_vol = LOG(h / (l + 1e-9))**2
    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
    
    # Rank-transform before smoothing to ensure robust cross-sectional distribution
    # This prevents extreme outliers from dominating the signal
    ranked_alpha = ZSCORE(conditioned_alpha)
    
    # Reduced decay window (20 bars) to improve signal recency and lower turnover costs
    # This balances execution latency against the need for stable ranking
    smoothed_alpha = DECAYLINEAR(ranked_alpha, 20)
    
    # Final cross-sectional normalization
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6174 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4723 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8968 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0620 | RankICIR на окне допуска |
| `sharpe_val` | +0.5655 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2628 | Calmar там же |
| `mdd_val` | +0.4054 | максимальная просадка там же |
| `b2_sharpe` | -1.5608 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3442 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0243 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +435.8564 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9295 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8531 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`c175950c`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
The previous factor suffered from high turnover and noise due to direct residual-momentum signals. By incorporating Parkinson volatility for regime-based scaling and reducing the smoothing window, we stabilize the signal and improve execution efficiency.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated Parkinson volatility (high/low range) as a conditioning term to down-weight noisy reversal signals during high-volatility regimes.** — High volatility often indicates unreliable price discovery; normalizing by range vol dampens signal strength during these periods to improve quality.
2. **Reduced signal smoothing window and switched to rank-based transformation.** — Decreasing the decay window improves signal recency and RankIC, while ranking before smoothing ensures a stable cross-sectional distribution, reducing sensitivity to outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a7f41ecb` | 4 | evolved | -0.6174 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3d70a220.py
+++ child/a7f41ecb.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT
+from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and liquidity metrics into wide format
+    # Unstacking necessary price and volume metrics
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     
     # Calculate components of reversal: overnight gap and intraday pressure
-    # Overnight gap reversal: high gap often leads to mean reversion
+    # These capture microstructure inefficiencies that revert over time
     overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday pressure: distance from VWAP (liquidity friction proxy)
     intraday_pressure = (c / v) - 1
     
-    # Base reversal signal
+    # Base reversal signal combined with liquidity weighting
+    # Filtering by ret/value prioritizes reversal in low-volume, noisy price moves
     raw_alpha = - (overnight_ret + intraday_pressure)
+    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
     
-    # Amihud-style liquidity conditioning: 
-    # We scale by (abs(ret) / value) to prioritize reversal in names where 
-    # price moves are not supported by high ruble turnover (price discovery noise).
-    # Replacing 0 with small constant to avoid division errors.
-    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
-    conditioned_alpha = raw_alpha * liquidity_filter
+    # Parkinson Volatility conditioning
+    # High range vol indicates regime instability; penalize signals here to maintain robustness
+    parkinson_vol = LOG(h / (l + 1e-9))**2
+    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
     
-    # Smoothing with a longer decay (60 bars) to curb signal turnover 
-    # and improve information decay horizon (from 2.3 bars to higher).
-    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
+    # Rank-transform before smoothing to ensure robust cross-sectional distribution
+    # This prevents extreme outliers from dominating the signal
+    ranked_alpha = ZSCORE(conditioned_alpha)
     
-    # Cross-sectional normalization to ensure stable ranking across names
+    # Reduced decay window (20 bars) to improve signal recency and lower turnover costs
+    # This balances execution latency against the need for stable ranking
+    smoothed_alpha = DECAYLINEAR(ranked_alpha, 20)
+    
+    # Final cross-sectional normalization
     return ZSCORE(smoothed_alpha)
```

