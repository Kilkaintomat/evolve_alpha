# Фактор `aaa2a6c1` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking price and volume components for vectorized computation
    # Using adj_close for momentum and vwap for volume-price deviation assessment
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure to capture microstructure frictions
    # Deviation of close from VWAP is a proxy for short-term liquidity-driven mispricing
    price_pressure = (close / vwap) - 1
    
    # Calculate 60-day average daily volume (ADV) to normalize signals
    # Normalization by ADV filters for liquidity, reducing noise from illiquid assets
    adv60 = TS_MEAN(volume, 60)
    adv60 = adv60.replace(0, 1e-6)
    
    # Signal construction: price pressure normalized by liquidity
    # We utilize a more persistent 60-day EMA to reduce churn and improve signal stability
    # The higher smoothing window targets a reduction in signal turnover as per family lineage
    raw_signal = price_pressure / adv60
    smoothed_signal = EMA(raw_signal, 60)
    
    # Apply cross-sectional ZSCORE to ensure the factor is relative and distribution-invariant
    # across the 50-stock universe. This standardizes the signal for the beta-neutral book projection.
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.0118 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.9185 | она же до штрафа за оборот |
| `rank_ic` | +0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9704 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1850 | RankICIR на окне допуска |
| `sharpe_val` | +0.3061 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4967 | Calmar там же |
| `mdd_val` | +0.3829 | максимальная просадка там же |
| `b2_sharpe` | -0.2080 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0373 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0792 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.2859 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9469 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a7215e23`; explore=`6c191064`; inspirations=`6e4b446a`, `d5ba88f5`

## Why this mutation
This model blends the successful price-pressure mechanism from the high-performing parent with a lower-churn smoothing approach to mitigate turnover penalties while incorporating liquidity normalization. By replacing the brittle, high-churn short-term RSI mechanism with a robust, volume-weighted structural anomaly, we expect the factor to persist longer across market regimes and reduce trading costs.

## Insights used
- parameter_tuning(rigid)(high): EMA(22) smoothing is overly rigid for the price-pressure signal. The signal turnover of 69.9 is high; increasing the EMA window to 40-60 bars will reduce turnover and improve signal stability.
- mechanism_design(beneficial)(high): The signal combines price pressure and range volatility linearly. Introduce an interaction with liquidity, such as dividing the signal by ADV, to filter out noise in illiquid names.
- mechanism_replacement(harmful)(high): Replace RSI (dc / abs(dc)) with a slower, persistent metric like trailing 60-day turnover-adjusted momentum or Amihud liquidity-risk premiums to distinguish from saturated price-momentum families.

## Concrete changes from the parent
1. **Increased the signal smoothing window from 22 to 60 days to reduce turnover and align with low-churn structural anomaly targets.** — High turnover (69.9) in the previous iteration penalized fitness; increasing the smoothing parameter anchors the signal in longer-term behavior, which is more robust against execution execution noise and turnover costs.
2. **Integrated an ADV-based denominator to normalize price-based signals by stock liquidity.** — Normalizing by ADV reduces the influence of noisy, illiquid symbols that can create erratic signal spikes, improving the signal-to-noise ratio in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aaa2a6c1` | 3 | evolved | -4.0118 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a7215e23` | 2 | evolved | -1.6511 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3a1847f5` | 1 | seed | -3.5035 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a7215e23.py
+++ child/aaa2a6c1.py
@@ -1,33 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, RANK
+from helper import ZSCORE, EMA, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and volume components
-    # Use adj_close for momentum, and high/low for range-based volatility
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstacking price and volume components for vectorized computation
+    # Using adj_close for momentum and vwap for volume-price deviation assessment
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-
-    # Parkinson range volatility proxy: (ln(H/L))^2
-    # This captures the price range independent of directionality
-    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0.5 * (y)**2)) )
     
-    # Volume-weighted price pressure: (Close/VWAP - 1)
-    # Normalizes price deviations by the volume-weighted average context
+    # Calculate volume-weighted price pressure to capture microstructure frictions
+    # Deviation of close from VWAP is a proxy for short-term liquidity-driven mispricing
     price_pressure = (close / vwap) - 1
-
-    # Liquidity-volatility interaction:
-    # We look for high relative volatility scaled by daily turnover (volume) intensity
-    # This highlights names with decoupling between trading activity and price range
-    signal = parkinson_vol * price_pressure
-
-    # Smoothing the signal ensures persistence (low turnover) 
-    # and reduces the impact of daily noise spikes
-    smoothed_signal = EMA(signal, 22)
-
-    # Cross-sectional ZSCORE standardizes the signal across the universe
-    # to ensure consistent rank-ordering regardless of absolute price levels
+    
+    # Calculate 60-day average daily volume (ADV) to normalize signals
+    # Normalization by ADV filters for liquidity, reducing noise from illiquid assets
+    adv60 = TS_MEAN(volume, 60)
+    adv60 = adv60.replace(0, 1e-6)
+    
+    # Signal construction: price pressure normalized by liquidity
+    # We utilize a more persistent 60-day EMA to reduce churn and improve signal stability
+    # The higher smoothing window targets a reduction in signal turnover as per family lineage
+    raw_signal = price_pressure / adv60
+    smoothed_signal = EMA(raw_signal, 60)
+    
+    # Apply cross-sectional ZSCORE to ensure the factor is relative and distribution-invariant
+    # across the 50-stock universe. This standardizes the signal for the beta-neutral book projection.
     return ZSCORE(smoothed_signal)
```

