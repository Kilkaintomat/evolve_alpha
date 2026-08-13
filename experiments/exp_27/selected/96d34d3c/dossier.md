# Фактор `96d34d3c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for rapid vectorization
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Intraday momentum (price pressure relative to VWAP) captures mean reversion/exhaustion
    intraday_pressure = (close / vwap) - 1

    # Overnight gap drift (Open vs Previous Close) highlights microstructure overnight shifts
    overnight_drift = (open_p / prev_close) - 1

    # Parkinson Volatility provides a robust proxy for idiosyncratic dispersion
    # Normalized range (high/low) squared
    range_log = np.log((high / low).clip(lower=1e-6))
    parkinson_vol = 0.5 * (range_log**2)

    # Composite signal construction: combining drift and pressure components
    # Scaling by volatility ensures we penalize high-dispersion, noisy regimes
    raw_signal = (intraday_pressure + overnight_drift) / (parkinson_vol + 1e-4)

    # Smoothing with 20-bar EMA to control turnover while responding faster than the 60-bar window
    # This balances the need for alpha decay with execution cost management
    smoothed = EMA(raw_signal, 20)

    # Final cross-sectional ranking to force a well-behaved input for the beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0521 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8295 | она же до штрафа за оборот |
| `rank_ic` | +0.0116 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1123 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0072 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3088 | RankICIR на окне допуска |
| `sharpe_val` | +1.1879 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1882 | Calmar там же |
| `mdd_val` | +0.3525 | максимальная просадка там же |
| `b2_sharpe` | +2.4647 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3714 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0713 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.0584 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8874 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`8b06de60`; inspirations=`def4d358`, `374997cf`

## Why this mutation
I am replacing the stagnant price-volume correlation mechanism with a multi-frequency decomposition of price pressure and liquidity risk. By isolating intraday microstructure (open-to-close) from relative price exhaustion (VWAP pressure) and scaling by idiosyncratic Parkinson volatility, the factor targets specific regime-based alpha rather than broad correlations.

## Insights used
- The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- Factor autocorrelation is 0.988, indicating extreme sluggishness. Introduce higher-frequency components or return-based differentials to break the stagnation and improve the RankIC decay horizon.
- Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.

## Concrete changes from the parent
1. **Implemented a multi-factor alpha signal combining intraday price pressure (Close/VWAP) and overnight gap drift (Open/Previous Close), normalized by a rolling Parkinson volatility.** — Moving away from long-window correlation (CORR60) to higher-frequency microstructure metrics addresses the stagnation and poor decay horizon. Normalizing by Parkinson range ensures the signal adapts to local volatility regimes, improving tail-risk performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96d34d3c` | 4 | evolved | -2.0521 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e90ddb9b.py
+++ child/96d34d3c.py
@@ -1,35 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, RANK, TS_MEAN
+from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary pricing and volume components for microstructure analysis
+    # Unstacking primitives for rapid vectorization
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = SHIFT(close, 1)
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    
-    # Calculate Parkinson volatility using LOG, more numerically stable than previous custom lambda
-    # This captures the price range independent of directionality
+
+    # Intraday momentum (price pressure relative to VWAP) captures mean reversion/exhaustion
+    intraday_pressure = (close / vwap) - 1
+
+    # Overnight gap drift (Open vs Previous Close) highlights microstructure overnight shifts
+    overnight_drift = (open_p / prev_close) - 1
+
+    # Parkinson Volatility provides a robust proxy for idiosyncratic dispersion
+    # Normalized range (high/low) squared
     range_log = np.log((high / low).clip(lower=1e-6))
     parkinson_vol = 0.5 * (range_log**2)
-    
-    # Volume-weighted price pressure: (Close/VWAP - 1)
-    # Captures significant intraday price deviations relative to the VWAP equilibrium
-    price_pressure = (close / vwap) - 1
-    
-    # Liquidity-volatility interaction: Normalize signal by recent volume mean (ADV proxy)
-    # This filters out noise in low-liquidity regimes to prevent false signals
-    adv = TS_MEAN(volume, 60)
-    adv_mask = (adv > 1e6).astype(float)
-    signal = parkinson_vol * price_pressure * adv_mask
-    
-    # Apply EMA smoothing to target reduced signal turnover
-    # Using a 40-bar window provides better stability against daily noise than the previous 22-bar window
-    smoothed_signal = EMA(signal, 40)
 
-    # Final cross-sectional normalization ensures the factor distribution is stable for Beta-neutral projection
-    # We use ZSCORE(RANK()) for robustness against outliers
-    return ZSCORE(RANK(smoothed_signal))+    # Composite signal construction: combining drift and pressure components
+    # Scaling by volatility ensures we penalize high-dispersion, noisy regimes
+    raw_signal = (intraday_pressure + overnight_drift) / (parkinson_vol + 1e-4)
+
+    # Smoothing with 20-bar EMA to control turnover while responding faster than the 60-bar window
+    # This balances the need for alpha decay with execution cost management
+    smoothed = EMA(raw_signal, 20)
+
+    # Final cross-sectional ranking to force a well-behaved input for the beta-neutral projection
+    return ZSCORE(RANK(smoothed))
```

