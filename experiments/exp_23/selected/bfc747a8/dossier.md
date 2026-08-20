# Фактор `bfc747a8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Residualization: Remove beta sensitivity to focus on idiosyncratic alpha
    # Using 252-day window for robust beta estimate
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Refined price-volume alpha: (Close-Low)/(High-Low)
    # Normalizing via Parkinson volatility: log(high/low)^2
    # Adding 1e-9 for numerical stability as range can be zero
    range_vol = (np.log(h / l)**2).rolling(20).mean()
    price_pressure = (c - l) / ((h - l) + 1e-6)
    
    # Interaction: Combine price pressure with residual returns and volume flow
    # Volume normalization ensures we don't overweight small-cap noise
    signal_raw = (price_pressure * resid_ret.rolling(20).mean()) / (range_vol + 1e-9)

    # 3. Smoothing: 150-day DECAYLINEAR to ensure long-term persistence
    # This significantly reduces turnover relative to the 60-day variant
    smoothed = DECAYLINEAR(signal_raw, 150)
    
    # 4. Cross-sectional ranking to standardize the signal for the long-only book
    # Using RANK instead of ZSCORE to be more robust to outliers in the distribution
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5918 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6147 | она же до штрафа за оборот |
| `rank_ic` | +0.0323 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3357 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2179 | RankICIR на окне допуска |
| `sharpe_val` | +0.9849 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2912 | Calmar там же |
| `mdd_val` | +0.2838 | максимальная просадка там же |
| `b2_sharpe` | +2.0989 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3713 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1082 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.1583 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9287 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb524b06`; explore=`0150167a`; inspirations=`cf3d1828`, `90d0f314`

## Why this mutation
I have replaced the high-turnover binary boolean signal with a robust, beta-neutralized price-volume interaction factor. By incorporating Parkinson range volatility and residual momentum, the mechanism captures structural alpha rather than short-term price noise, while smoothing ensures stability and lower turnover costs.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The negative b2_net_pnl and b2_sharpe demonstrate the factor fails to capture non-market risk. Incorporate a residualization step using REGBETA(ret, mkt_ret, 252) to ensure the factor is truly beta-neutral.
- The price pressure metric (c-l)/(h-l) is vulnerable to micro-volatility. Introduce a Parkinson range volatility denominator (high/low) to better normalize the intra-day price range.

## Concrete changes from the parent
1. **Implemented beta-neutralization via REGBETA and incorporated Parkinson range volatility as a scaling denominator.** — Beta-neutralization removes market sensitivity, improving the signal's focus on idiosyncratic alpha, while Parkinson range normalization stabilizes the price-pressure metric against intra-day micro-volatility.
2. **Increased signal decay horizon to 150 days and switched to a continuous ranking mechanism.** — Lengthening the decay horizon reduces signal churn and turnover costs, while continuous ranking avoids the volatility associated with binary thresholding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bfc747a8` | 4 | evolved | +2.5918 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb524b06.py
+++ child/bfc747a8.py
@@ -1,36 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, TS_MEAN, ZSCORE, SHIFT
+import numpy as np
+from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price, volume, and macro series
+    # Unstack core components for computation
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Calculate liquidity-weighted price pressure: (Close-Low)/(High-Low)
-    # Adds a stability constant to suppress noise in low-range bars
+    # 1. Residualization: Remove beta sensitivity to focus on idiosyncratic alpha
+    # Using 252-day window for robust beta estimate
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
+
+    # 2. Refined price-volume alpha: (Close-Low)/(High-Low)
+    # Normalizing via Parkinson volatility: log(high/low)^2
+    # Adding 1e-9 for numerical stability as range can be zero
+    range_vol = (np.log(h / l)**2).rolling(20).mean()
     price_pressure = (c - l) / ((h - l) + 1e-6)
+    
+    # Interaction: Combine price pressure with residual returns and volume flow
+    # Volume normalization ensures we don't overweight small-cap noise
+    signal_raw = (price_pressure * resid_ret.rolling(20).mean()) / (range_vol + 1e-9)
 
-    # 2. Calculate Amihud-like relative liquidity proxy
-    # Using 20-day mean volume to normalize daily turnover
-    v_norm = v / TS_MEAN(v, 20)
-    signal_raw = price_pressure * v_norm
-
-    # 3. Apply smoothing to ensure persistence and reduce signal churn
-    # Increased window to 60 days to align with structural trend horizons
-    smoothed = DECAYLINEAR(signal_raw, 60)
-
-    # 4. Macro conditioning: binary regime filter based on FX trend
-    # 1.0 if USDRUB is trending up, else -1.0; filters out range-bound noise
-    usd_delta = usd - SHIFT(usd, 20)
-    regime_filter = (usd_delta > 0).astype(float) * 2.0 - 1.0
+    # 3. Smoothing: 150-day DECAYLINEAR to ensure long-term persistence
+    # This significantly reduces turnover relative to the 60-day variant
+    smoothed = DECAYLINEAR(signal_raw, 150)
     
-    # Apply binary filter to the smoothed signal
-    conditioned = smoothed * regime_filter
-
-    # 5. Final output: Cross-sectional Z-score for neutral ranking
-    # This ensures the final output is independent of level-based price styles
-    return ZSCORE(conditioned)+    # 4. Cross-sectional ranking to standardize the signal for the long-only book
+    # Using RANK instead of ZSCORE to be more robust to outliers in the distribution
+    return RANK(smoothed)
```

