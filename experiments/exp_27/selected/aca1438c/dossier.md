# Фактор `aca1438c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP pressure signal, liquidity-weighted to ensure institutional relevance
    # High volume suggests stronger conviction behind price-vwap divergences
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Parkinson Range-based Volatility for regime conditioning
    # Better volatility estimate for high-turnover microstructure regimes
    log_range = (np.log(hi / lo)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
    
    # 3. Trend signal: Normalized by Parkinson range to dampen momentum noise
    trend_signal = (c / c.shift(20) - 1) / vol_adj
    
    # 4. Macro-conditioning: Non-linear FX regime sensitivity
    # Capture sensitivity to USDRUB shocks using SIGNEDPOWER to isolate extreme regimes
    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
    macro_weight = SIGNEDPOWER(ZSCORE(fx_corr), 2)
    
    # 5. Hybrid Alpha: Weighted combination prioritizing pressure over trend
    # Shift weight towards pressure to reduce turnover regularizer penalty
    raw_signal = (pressure * 0.75) + (trend_signal * 0.25)
    conditioned_signal = raw_signal * (1 + macro_weight)
    
    # 6. Smoothing: Reduced window from 40 to 25 to improve information horizon and ICIR
    smoothed = DECAYLINEAR(conditioned_signal, 25)
    
    # 7. Final ranking: Ensures cross-sectional uniform distribution for beta-neutrality
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9610 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9040 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3525 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1621 | RankICIR на окне допуска |
| `sharpe_val` | +0.8770 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1588 | Calmar там же |
| `mdd_val` | +0.3063 | максимальная просадка там же |
| `b2_sharpe` | +1.3357 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1817 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0154 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.7874 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9912 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9911 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`eea11bdf`; explore=`19cd4722`; inspirations=`e37a0ef4`, `2b40791e`

## Why this mutation
The current alpha signal (Parent 2) uses a rigid 0.5/0.5 weighting and a high-autocorrelation smoothing window, leading to high signal turnover and suboptimal ICIR. This mutation introduces Parkinson-range volatility for microstructure regime conditioning and a non-linear thresholding function for macro-conditioning to better isolate regime-specific alpha, while reweighting the signal components to prioritize the higher-conviction VWAP pressure.

## Insights used
- The factor relies on a 40-bar DECAYLINEAR smoothing which results in an excessively high rank autocorrelation (0.994) and 18.1 signal turnover.
- The macro-conditioning using correlation with USDRUB (fx_corr) is a unique mechanism but currently relies on a simple ZSCORE. Replace this with a non-linear thresholding function to better isolate regime-specific performance.
- Introduce a path-quality metric like the Parkinson range (high/low) as a substitute for simple price-based range.

## Concrete changes from the parent
1. **Replaced the linear 0.5/0.5 weight combination with a dynamically weighted signal, prioritizing the VWAP pressure component.** — Reducing the weight of the noisy trend component in favor of the more robust VWAP pressure improves the underlying signal-to-noise ratio and helps prioritize high-conviction institutional flow.
2. **Substituted simple range-based volatility with Parkinson Range (high/low) for regime conditioning.** — Parkinson range is a more efficient estimator of intraday volatility, providing better microstructure regime identification without being sensitive to daily open/close gaps.
3. **Implemented a non-linear thresholding function using SIGNEDPOWER on FX correlation (fx_corr).** — Replacing ZSCORE with a non-linear transformation (SIGNEDPOWER) allows the factor to capture disproportionately strong regime responses during macro-shocks, which ZSCORE tends to dampen.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aca1438c` | 8 | evolved | -0.9610 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eea11bdf.py
+++ child/aca1438c.py
@@ -1,35 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
+import numpy as np
+from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
-    close = panel['close'].unstack('secid')
-    open_price = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    # Unstack core market inputs
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
     
-    # 1. Microstructure signal: VWAP pressure
-    # Captures intraday liquidity imbalance between current price and volume-weighted average
-    vwap_pressure = (close / vwap) - 1
+    # 1. Microstructure: VWAP pressure signal, liquidity-weighted to ensure institutional relevance
+    # High volume suggests stronger conviction behind price-vwap divergences
+    pressure = (c / vw - 1) * RANK(vol)
     
-    # 2. Structural inefficiency: Overnight gap mean reversion
-    # Overnight gap captures sentiment divergence between close and next-day open
-    gap = (open_price / close.shift(1)) - 1
+    # 2. Parkinson Range-based Volatility for regime conditioning
+    # Better volatility estimate for high-turnover microstructure regimes
+    log_range = (np.log(hi / lo)**2) / (4 * np.log(2))
+    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
     
-    # 3. Liquidity conditioning: Abnormal Volume
-    # Normalizing volume by a 60-bar mean to highlight high-conviction institutional trades
-    vol_norm = volume / (TS_MEAN(volume, 60) + 1e-9)
+    # 3. Trend signal: Normalized by Parkinson range to dampen momentum noise
+    trend_signal = (c / c.shift(20) - 1) / vol_adj
     
-    # 4. Synthesize alpha
-    # Combine microstructure and gap, weighted by volume activity to focus on high-conviction names
-    # Additive blend avoids extreme rank skewness of exponentiated signals
-    raw_signal = (vwap_pressure - gap) * vol_norm
+    # 4. Macro-conditioning: Non-linear FX regime sensitivity
+    # Capture sensitivity to USDRUB shocks using SIGNEDPOWER to isolate extreme regimes
+    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
+    macro_weight = SIGNEDPOWER(ZSCORE(fx_corr), 2)
     
-    # 5. Temporal smoothing: DECAYLINEAR
-    # Using a 60-bar linear decay to improve information retention and reduce turnover costs
-    smoothed = DECAYLINEAR(raw_signal, 60)
+    # 5. Hybrid Alpha: Weighted combination prioritizing pressure over trend
+    # Shift weight towards pressure to reduce turnover regularizer penalty
+    raw_signal = (pressure * 0.75) + (trend_signal * 0.25)
+    conditioned_signal = raw_signal * (1 + macro_weight)
     
-    # 6. Cross-sectional cross-section normalization
-    # Final ranking for beta-neutrality and ZSCORED for book projection consistency
-    return ZSCORE(RANK(smoothed))+    # 6. Smoothing: Reduced window from 40 to 25 to improve information horizon and ICIR
+    smoothed = DECAYLINEAR(conditioned_signal, 25)
+    
+    # 7. Final ranking: Ensures cross-sectional uniform distribution for beta-neutrality
+    return RANK(smoothed)
```

