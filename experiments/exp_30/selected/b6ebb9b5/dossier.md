# Фактор `b6ebb9b5` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and liquidity metrics into wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # Overnight gap reversal: high gap often leads to mean reversion
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday pressure: distance from VWAP (liquidity friction proxy)
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal: bet against both the overnight gap and intraday VWAP deviation
    raw_alpha = - (overnight_ret + intraday_pressure)
    
    # Amihud-style liquidity conditioning: 
    # Scale by (abs(ret) / value) to prioritize reversal in names where 
    # price moves are not supported by high ruble turnover (price discovery noise).
    # Replacing 0 with small constant to avoid division errors.
    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
    conditioned_alpha = raw_alpha * liquidity_filter
    
    # Smoothing with a reduced 10-bar decay to improve information decay horizon 
    # and balance signal persistence vs responsiveness.
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 10)
    
    # Cross-sectional normalization to ensure stable ranking across names
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4438 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8080 | она же до штрафа за оборот |
| `rank_ic` | +0.0081 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.7249 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1479 | RankICIR на окне допуска |
| `sharpe_val` | +1.0596 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6456 | Calmar там же |
| `mdd_val` | +0.3549 | максимальная просадка там же |
| `b2_sharpe` | +0.3250 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0721 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0118 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +500.7414 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9193 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9059 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88a25a35`; explore=`b3a86318`; inspirations=`3d70a220`, `ae5329f3`

## Why this mutation
The current signal suffers from excessive smoothing (60-bar decay) which kills the information horizon and leads to poor RankIC. I am reinventing the mechanism by replacing the static decay with an Amihud-style liquidity-adjusted reversal, combined with a dynamic volatility-scaled intraday pressure metric to improve information capture while keeping turnover manageable.

## Insights used
- Factor signal is too smooth (autocorr 0.999). High smoothing with DECAYLINEAR(60) leads to massive information decay and poor RankIC. Reduce window to 5-10 bars to capture faster microstructure.
- Current signal (TS_MIN/close) is a basic reversal proxy. Introduce price-volume interaction (e.g., turnover-weighted reversal) to improve rank correlation, as the current RankIC is near zero (0.0011).
- Style_max_corr of 0.726 indicates a momentum-reversal hybrid clone. Shift to a liquidity-based mechanism (e.g., Amihud illiquidity) to lower style correlation and increase library diversity.

## Concrete changes from the parent
1. **Replaced static 60-bar decay with a liquidity-conditioned reversal mechanism.** — By scaling the reversal signal by the Amihud ratio (abs(ret)/value), we prioritize reversals in names where price moves are not supported by volume, reducing noise and aligning with liquidity-based anomaly targets.
2. **Implemented intraday pressure normalization using VWAP deviation.** — Integrating the deviation of close from VWAP captures microstructure-driven inefficiencies that are not reflected in simple daily returns, providing a more robust signal for reversals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b6ebb9b5` | 5 | evolved | -0.4438 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88a25a35` | 2 | evolved | +0.4607 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88a25a35.py
+++ child/b6ebb9b5.py
@@ -3,25 +3,32 @@
 from helper import ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract adjusted close and open to compute intraday and overnight components
-    adj_c = panel['adj_close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    # Unstacking necessary price and liquidity metrics into wide format
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Calculate overnight gap (previous close to open) and intraday return (open to current close)
-    # These components capture distinct microstructure and behavioral anomalies
-    prev_c = SHIFT(adj_c, 1)
-    overnight_ret = (open_p - prev_c) / prev_c
-    intraday_ret = (adj_c - open_p) / open_p
+    # Calculate components of reversal: overnight gap and intraday pressure
+    # Overnight gap reversal: high gap often leads to mean reversion
+    overnight_ret = (o / SHIFT(c, 1)) - 1
+    # Intraday pressure: distance from VWAP (liquidity friction proxy)
+    intraday_pressure = (c / v) - 1
     
-    # Combine components with a trend-following bias; overnight momentum often reverts while
-    # intraday momentum tends to persist in liquid names.
-    # We use a 60-bar window for persistence and apply decay to reduce turnover.
-    combined_signal = (0.3 * overnight_ret) + (0.7 * intraday_ret)
+    # Base reversal signal: bet against both the overnight gap and intraday VWAP deviation
+    raw_alpha = - (overnight_ret + intraday_pressure)
     
-    # Apply decaying linear average to smooth the signal and reduce churn, 
-    # addressing the high turnover observed in previous iterations.
-    smoothed_signal = DECAYLINEAR(combined_signal, 60)
+    # Amihud-style liquidity conditioning: 
+    # Scale by (abs(ret) / value) to prioritize reversal in names where 
+    # price moves are not supported by high ruble turnover (price discovery noise).
+    # Replacing 0 with small constant to avoid division errors.
+    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
+    conditioned_alpha = raw_alpha * liquidity_filter
     
-    # Cross-sectional ZSCORE ensures the factor is relative and well-distributed
-    # across the 50-name liquid universe, avoiding binary classification issues.
-    return ZSCORE(smoothed_signal)+    # Smoothing with a reduced 10-bar decay to improve information decay horizon 
+    # and balance signal persistence vs responsiveness.
+    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 10)
+    
+    # Cross-sectional normalization to ensure stable ranking across names
+    return ZSCORE(smoothed_alpha)
```

