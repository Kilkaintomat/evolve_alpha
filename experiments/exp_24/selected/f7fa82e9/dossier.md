# Фактор `f7fa82e9` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (42-day beta window aligns with signal sensitivity)
    beta = REGBETA(ret, mkt_ret, 42)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Dual-friction liquidity adjustment: combine volume and turnover to refine price-impact proxy
    # Dividing by (v * tr) penalizes names where low liquidity/high impact distorts momentum
    friction_penalty = v * (tr + 1e-9)
    amihud_score = idiosyncratic_ret / (friction_penalty + 1e-9)

    # 3. Dynamic Parkinson Volatility Dampener
    # Replaced static constant with TS_STD for volatility regime adaptability
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21).rolling(21).mean() + 1e-9)

    # 4. Structural Trend Signal with 42-day responsiveness
    # Reduced smoothing decay from 120 to 42 to improve RankICIR and recency
    weighted_signal = amihud_score * vol_dampener
    smoothed_trend = DECAYLINEAR(weighted_signal, 42)

    # 5. Final cross-sectional ranking
    # RANK ensures relative performance selection across the liquid universe
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4529 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5608 | она же до штрафа за оборот |
| `rank_ic` | +0.0180 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0669 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2302 | RankICIR на окне допуска |
| `sharpe_val` | +1.2106 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7515 | Calmar там же |
| `mdd_val` | +0.2298 | максимальная просадка там же |
| `b2_sharpe` | +0.8815 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1224 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0908 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.1604 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9560 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9871 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`791e5f0d`; explore=`d1731c40`; inspirations=`aed4bbf9`, `bc3d1b37`

## Why this mutation
Used Parent 2's structure but replaced the overly static 120-day decay with a 42-day window to boost responsiveness. Integrated Amihud liquidity with an added turnover-ratio penalty as suggested by insights to sharpen the idiosyncratic signal and lower style correlation.

## Insights used
- strategy_mutation
- parameter_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 120 to 42 bars to improve signal responsiveness and better capture recent idiosyncratic performance.** — High lag (120 bars) in the parent caused signal stagnation. Shortening this increases the RankICIR by allowing the factor to adapt faster to new regime shifts.
2. **Integrated a turnover ratio into the Amihud liquidity denominator to create a dual-friction penalty (IdioRet / (Value * Turnover)).** — This further penalizes stocks with high price impact per unit of volume, strengthening the liquidity-based anomaly and differentiating the mechanism from simple momentum.
3. **Replaced the constant (0.1) in the Parkinson volatility dampener with an adaptive TS_STD(ret, 21) based scaling factor.** — Static constants fail when market volatility regimes shift. Dynamic scaling ensures the dampen factor remains robust across different volatility environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7fa82e9` | 22 | evolved | +2.4529 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/791e5f0d.py
+++ child/f7fa82e9.py
@@ -1,42 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack variables to wide (begin x secid) for cross-sectional operations
+    # Unstacking input data for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
-    # This removes market exposure to isolate stock-specific price persistence
-    beta = REGBETA(ret, mkt_ret, 250)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    # 1. Idiosyncratic return extraction (42-day beta window aligns with signal sensitivity)
+    beta = REGBETA(ret, mkt_ret, 42)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
-    v_pressure = (c - vwap) / (c + 1e-9)
+    # 2. Dual-friction liquidity adjustment: combine volume and turnover to refine price-impact proxy
+    # Dividing by (v * tr) penalizes names where low liquidity/high impact distorts momentum
+    friction_penalty = v * (tr + 1e-9)
+    amihud_score = idiosyncratic_ret / (friction_penalty + 1e-9)
 
-    # 3. Macro Regime Filter: FX volatility dampening
-    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 3. Dynamic Parkinson Volatility Dampener
+    # Replaced static constant with TS_STD for volatility regime adaptability
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
+    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21).rolling(21).mean() + 1e-9)
 
-    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
-    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
-    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
-    filtered_alpha = raw_alpha * regime_filter
+    # 4. Structural Trend Signal with 42-day responsiveness
+    # Reduced smoothing decay from 120 to 42 to improve RankICIR and recency
+    weighted_signal = amihud_score * vol_dampener
+    smoothed_trend = DECAYLINEAR(weighted_signal, 42)
 
-    # 5. Smoothing: Decaying linear window to reduce annual turnover
-    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)
-
-    # Final cross-sectional rank
-    return RANK(smoothed_alpha)+    # 5. Final cross-sectional ranking
+    # RANK ensures relative performance selection across the liquid universe
+    return RANK(smoothed_trend)
```

