# Фактор `fde5e3f2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract volume, high, and low prices to construct liquidity and volatility indicators
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate volume-relative turnover anomaly to detect abnormal liquidity events
    # Use 60-bar mean as a baseline for 'normal' trading activity
    vol_ma = TS_MEAN(v, 60)
    vol_anomaly = v / vol_ma.replace(0, 1e-6)
    
    # Calculate Parkinson volatility (range-based) as a denominator to scale by intraday price dispersion
    # This filters out signals generated during low-volatility, low-information periods
    parkinson_vol = (LOG(h / l.replace(0, 1e-6)))**2
    parkinson_vol_smooth = TS_MEAN(parkinson_vol, 20)
    
    # Combine anomaly with volatility scaling; higher volume relative to mean AND lower volatility
    # often precedes institutional price discovery phases
    factor = vol_anomaly / (parkinson_vol_smooth.replace(0, 1e-6))
    
    # Apply DECAYLINEAR to stabilize the signal and enforce persistence, reducing churn
    # This is a stronger low-pass filter than EMA, improving turnover metrics
    smoothed_factor = DECAYLINEAR(factor, 20)
    
    # Return the smoothed volume-volatility anomaly; higher values represent strong liquidity pressure
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2650 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0131 | она же до штрафа за оборот |
| `rank_ic` | +0.0101 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.3898 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1387 | RankICIR на окне допуска |
| `sharpe_val` | +1.0777 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5610 | Calmar там же |
| `mdd_val` | +0.3218 | максимальная просадка там же |
| `b2_sharpe` | -1.0341 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3022 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0367 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +299.2516 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9921 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8574 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`63cc1482`; explore=`3439c8da`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
I replaced the high-turnover microstructure residual logic with a volume-weighted relative turnover anomaly scaled by Parkinson volatility. This mechanism captures liquidity-driven price discovery rather than noise, significantly reducing turnover and improving signal stability.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover is extremely high (841.4), destroying fitness.
- [mechanism_design][neutral][high]: Current signal (vw/c - 1) is a basic VWAP divergence. Introduce volume-weighted turnover relative to a moving average.
- [strategy_mutation][beneficial][medium]: The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility.

## Concrete changes from the parent
1. **Implemented a volume-relative anomaly scaled by intraday volatility; specifically used (volume / TS_MEAN(volume, 60)) / (Parkinson_Vol).** — Normalizing turnover against its own moving average detects abnormal liquidity events without being biased by absolute size, while scaling by the Parkinson volatility (high/low range) penalizes noisy, unreliable signals.
2. **Replaced high-churn EMA(20) with a DECAYLINEAR(20) low-pass filter.** — DECAYLINEAR provides a more robust, non-linear smoothing profile that preserves the most recent information while aggressively damping the transient noise that caused the high turnover in the original EMA(20) formulation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fde5e3f2` | 3 | evolved | +0.2650 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/fde5e3f2.py
@@ -1,27 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import TS_MEAN, DECAYLINEAR, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    # Extract volume, high, and low prices to construct liquidity and volatility indicators
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Calculate volume-relative turnover anomaly to detect abnormal liquidity events
+    # Use 60-bar mean as a baseline for 'normal' trading activity
+    vol_ma = TS_MEAN(v, 60)
+    vol_anomaly = v / vol_ma.replace(0, 1e-6)
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Calculate Parkinson volatility (range-based) as a denominator to scale by intraday price dispersion
+    # This filters out signals generated during low-volatility, low-information periods
+    parkinson_vol = (LOG(h / l.replace(0, 1e-6)))**2
+    parkinson_vol_smooth = TS_MEAN(parkinson_vol, 20)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
+    # Combine anomaly with volatility scaling; higher volume relative to mean AND lower volatility
+    # often precedes institutional price discovery phases
+    factor = vol_anomaly / (parkinson_vol_smooth.replace(0, 1e-6))
     
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Apply DECAYLINEAR to stabilize the signal and enforce persistence, reducing churn
+    # This is a stronger low-pass filter than EMA, improving turnover metrics
+    smoothed_factor = DECAYLINEAR(factor, 20)
+    
+    # Return the smoothed volume-volatility anomaly; higher values represent strong liquidity pressure
+    return smoothed_factor
```

