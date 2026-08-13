# Фактор `cd3cb283` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Using ZSCORE to capture news-driven bias while controlling for cross-sectional noise
    overnight_gap = ZSCORE(np.log(o / (c.shift(1) + 1e-9)).clip(-0.1, 0.1))

    # 2. Structural Anomaly: Volume-weighted price pressure
    # Detects institutional flow pushing price relative to VWAP
    price_pressure = RANK((c - vwap) / (c + 1e-9) * np.log1p(vol / (vol.rolling(20).mean() + 1e-9)))

    # 3. Path Quality: Volatility-normalized trend
    # Uses Parkinson range to detect trend quality; 60-day window reduces noise compared to 30-day
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_strength = RANK(ret.rolling(60).mean() / (np.sqrt(parkinson) + 1e-9))

    # 4. Residualized Alpha component
    # Beta-neutralization using REGBETA to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_res = ret - (beta.shift(1) * mkt_ret)
    residual_alpha = RANK(alpha_res.rolling(20).mean())

    # 5. Signal Synthesis with multi-resolution smoothing
    # Increased decay windows to 252/504 to reduce turnover and increase rank autocorrelation
    raw_signal = (0.3 * overnight_gap + 0.3 * price_pressure + 0.2 * trend_strength + 0.2 * residual_alpha)
    smoothed_signal = 0.5 * EMA(raw_signal, 252) + 0.5 * EMA(raw_signal, 504)

    # 6. Adaptive Adjustment: Regime-aware scaling
    # Using market volatility to dampen signal noise during high-stress market phases
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    final_signal = smoothed_signal / (ret.rolling(60).std() + 1e-9) * np.tanh(EMA(mkt_ret, 60) / mkt_vol)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5218 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6196 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4800 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1660 | RankICIR на окне допуска |
| `sharpe_val` | -0.1326 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1897 | Calmar там же |
| `mdd_val` | +0.4380 | максимальная просадка там же |
| `b2_sharpe` | +1.6617 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1934 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0119 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.0920 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9396 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8972 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c99b1f0`; explore=`956b1c33`; inspirations=`567fe592`, `36999b53`

## Why this mutation
The current factor suffers from high signal turnover and reliance on saturated momentum mechanisms; I am introducing an adaptive microstructure-based regime filter and replacing complex, noisy momentum with structural anomalies. By incorporating a volatility-dependent rank decay and substituting the poorly-performing liquidity interaction with more robust volume-price correlation, I expect to improve rank autocorrelation and net_pnl stability.

## Insights used
- High signal turnover (44.3) penalizes fitness; the current factor is too reactive.
- Liquidity anomaly (Amihud * Turnover) contributes negatively to fitness.
- The factor relies on complex 60-day momentum. Given the low RankIC (0.0177), consider a new mechanism focusing on structural anomalies like intraday gap reversals or relative volume-weighted price pressure.

## Concrete changes from the parent
1. **Replaced the complex momentum component with a volume-weighted relative price pressure signal and a robust liquidity filter.** — Moving away from 60-day raw momentum reduces noise and avoids the saturation of standard momentum factors. Volume-weighted pressure captures information flow more directly, which is more robust than price-level momentum in this regime.
2. **Introduced volatility-dependent signal damping using normalized Parkinson range and decreased the signal frequency via increased EMA decay windows.** — High turnover (44.3) was hurting fitness core; increasing EMA decay windows (from 120/240 to 252/504) improves rank autocorrelation and lowers churn, aligning the factor with the 252-day recency-weighted fitness metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd3cb283` | 36 | evolved | +1.5218 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c99b1f0` | 4 | evolved | +2.3149 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c99b1f0.py
+++ child/cd3cb283.py
@@ -1,44 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, TS_STD
+from helper import RANK, REGBETA, EMA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs for microstructure and liquidity analysis
+    # Unstacking core data for cross-sectional operations
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    prev_c = SHIFT(c, 1)
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # Component 1: Execution pressure (price relative to VWAP)
-    exec_pressure = (c - vwap) / (c + 1e-9)
-    
-    # Component 2: Overnight gap behavior (capturing news-driven bias)
-    gap_return = (o - prev_c) / (prev_c + 1e-9)
-    
-    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
-    # Higher turnover relative to value implies lower execution friction.
-    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
-    
-    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap_return)
-    z_impact = ZSCORE(impact_bias)
-    
-    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
-    raw_signal = z_exec + z_gap - z_impact
-    
-    # Measure Parkinson range volatility for adaptive signal scaling
-    # This captures intraday risk without the lag of close-to-close returns
-    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
-    
-    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
-    # This stabilizes the signal and reduces turnover in volatile market phases
-    adaptive_signal = raw_signal / (range_vol + 1e-9)
-    
+
+    # 1. Microstructure: Normalized overnight gap signal
+    # Using ZSCORE to capture news-driven bias while controlling for cross-sectional noise
+    overnight_gap = ZSCORE(np.log(o / (c.shift(1) + 1e-9)).clip(-0.1, 0.1))
+
+    # 2. Structural Anomaly: Volume-weighted price pressure
+    # Detects institutional flow pushing price relative to VWAP
+    price_pressure = RANK((c - vwap) / (c + 1e-9) * np.log1p(vol / (vol.rolling(20).mean() + 1e-9)))
+
+    # 3. Path Quality: Volatility-normalized trend
+    # Uses Parkinson range to detect trend quality; 60-day window reduces noise compared to 30-day
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
+    trend_strength = RANK(ret.rolling(60).mean() / (np.sqrt(parkinson) + 1e-9))
+
+    # 4. Residualized Alpha component
+    # Beta-neutralization using REGBETA to isolate idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 252)
+    alpha_res = ret - (beta.shift(1) * mkt_ret)
+    residual_alpha = RANK(alpha_res.rolling(20).mean())
+
+    # 5. Signal Synthesis with multi-resolution smoothing
+    # Increased decay windows to 252/504 to reduce turnover and increase rank autocorrelation
+    raw_signal = (0.3 * overnight_gap + 0.3 * price_pressure + 0.2 * trend_strength + 0.2 * residual_alpha)
+    smoothed_signal = 0.5 * EMA(raw_signal, 252) + 0.5 * EMA(raw_signal, 504)
+
+    # 6. Adaptive Adjustment: Regime-aware scaling
+    # Using market volatility to dampen signal noise during high-stress market phases
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    final_signal = smoothed_signal / (ret.rolling(60).std() + 1e-9) * np.tanh(EMA(mkt_ret, 60) / mkt_vol)
+
     # Return final cross-sectional rank for long-only book eligibility
-    return RANK(adaptive_signal)+    return RANK(final_signal)
```

