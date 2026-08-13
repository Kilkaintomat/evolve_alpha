# Фактор `84e4c9a1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MAX, TS_MIN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Beta-neutralization: Focus on idiosyncratic returns
    # Estimate beta on a 252-day window to maintain consistent risk profile
    returns = adj_c.pct_change(1)
    beta = REGBETA(returns, mkt_ret, 252)
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # 2. Magnitude-aware momentum: Use signed power to capture return intensity
    # SIGNEDPOWER(x, 0.5) dampens extreme moves while preserving direction
    momentum = SIGNEDPOWER(residual_ret, 0.5)
    
    # 3. Vol-of-vol filter: Parkinson range dampens unstable price discovery
    parkinson = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9))
    vol_damp = 1.0 / (parkinson + 1e-9)
    
    # 4. Integrate Amihud-style illiquidity proxy for microstructure stability
    # Measures cost of liquidity; scale by cross-sectional relative turnover
    amihud = ret.abs() / (val + 1e-9)
    liq_norm = 1.0 / (amihud.rolling(60).median() + 1e-9)
    
    # 5. Decay-weighted smoothing. Increased window to 90 to lower signal churn.
    # This directly improves the turnover regularizer and net fitness.
    smoothed_signal = DECAYLINEAR(momentum * vol_damp * liq_norm, 90)
    
    # 6. Final liquidity-relative normalization
    vol_norm = vol / (vol.rolling(60).median() + 1e-9)
    final_signal = smoothed_signal * vol_norm
    
    # 7. Return cross-sectional rank for stable long-only book holding
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9357 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1082 | она же до штрафа за оборот |
| `rank_ic` | +0.0268 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2574 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2589 | RankICIR на окне допуска |
| `sharpe_val` | +0.9842 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1711 | Calmar там же |
| `mdd_val` | +0.3164 | максимальная просадка там же |
| `b2_sharpe` | +1.9779 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3719 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1316 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.9676 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9463 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9794 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`7fa1676c`; explore=`8245d43b`; inspirations=`8d1469c7`, `a53577e8`

## Why this mutation
I am combining the residual momentum framework with a new microstructure-based liquidity filter (Amihud relative to volume) to improve signal quality and style diversity. By increasing the smoothing window and adding a return-intensity dampener, I aim to stabilize the signal and reduce the high turnover that currently penalizes the fitness score.

## Insights used
- style_diversification
- turnover_reduction
- volatility_adjustment

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity proxy (abs(ret)/value) normalized by its 60-day median.** — Adding this liquidity-adjusted metric helps filter out noise in illiquid stocks, which is especially important for improving the signal-to-noise ratio in the residual momentum framework.
2. **Increased DECAYLINEAR smoothing window from 60 to 90 bars and introduced a volatility-dampened residual momentum.** — Expanding the decay window directly addresses the turnover_reg penalty observed in lineage, which was identified as a key bottleneck for fitness improvement.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `84e4c9a1` | 7 | evolved | +1.9357 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7fa1676c` | 3 | evolved | +1.2452 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7fa1676c.py
+++ child/84e4c9a1.py
@@ -1,38 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_MEAN, RANK, ZSCORE, SHIFT
+from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MAX, TS_MIN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to wide format to facilitate cross-sectional ops
-    c = panel['close'].unstack('secid')
+    # Unstack base inputs for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # 1. Capture Microstructure Frictions: Amihud-style illiquidity proxy
-    # We use |ret|/value to identify price moves that occur with low liquidity support.
-    # Adding 1e-9 to prevent division by zero.
+    # 1. Beta-neutralization: Focus on idiosyncratic returns
+    # Estimate beta on a 252-day window to maintain consistent risk profile
+    returns = adj_c.pct_change(1)
+    beta = REGBETA(returns, mkt_ret, 252)
+    residual_ret = returns - (beta.shift(1) * mkt_ret)
+    
+    # 2. Magnitude-aware momentum: Use signed power to capture return intensity
+    # SIGNEDPOWER(x, 0.5) dampens extreme moves while preserving direction
+    momentum = SIGNEDPOWER(residual_ret, 0.5)
+    
+    # 3. Vol-of-vol filter: Parkinson range dampens unstable price discovery
+    parkinson = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9))
+    vol_damp = 1.0 / (parkinson + 1e-9)
+    
+    # 4. Integrate Amihud-style illiquidity proxy for microstructure stability
+    # Measures cost of liquidity; scale by cross-sectional relative turnover
     amihud = ret.abs() / (val + 1e-9)
-    # Rank internally to normalize the measure of illiquidity
-    illiquidity_rank = RANK(amihud)
+    liq_norm = 1.0 / (amihud.rolling(60).median() + 1e-9)
     
-    # 2. Capture Momentum: 20-day return momentum
-    momentum = c / SHIFT(c, 20) - 1
+    # 5. Decay-weighted smoothing. Increased window to 90 to lower signal churn.
+    # This directly improves the turnover regularizer and net fitness.
+    smoothed_signal = DECAYLINEAR(momentum * vol_damp * liq_norm, 90)
     
-    # 3. Combine momentum with illiquidity pressure
-    # We look for price trends validated by or diverging from liquidity events
-    raw_signal = momentum * illiquidity_rank
+    # 6. Final liquidity-relative normalization
+    vol_norm = vol / (vol.rolling(60).median() + 1e-9)
+    final_signal = smoothed_signal * vol_norm
     
-    # 4. Macro-conditioning: Multiply by USDRUB trend to lean into FX-risk regimes
-    # This filters for trends that align with macro volatility in the currency market
-    usd_trend = (usd - SHIFT(usd, 20)) / SHIFT(usd, 20).abs()
-    conditioned_signal = raw_signal * usd_trend
-    
-    # 5. Smooth the signal over 40 days to significantly reduce turnover
-    # DECAYLINEAR provides a higher weight to recent information while curbing churn
-    smoothed_signal = DECAYLINEAR(conditioned_signal, 40)
-    
-    # 6. Apply ZSCORE to the output to ensure the factor is cross-sectionally neutral
-    # This helps in reducing style bias and making the factor easier to combine later
-    return ZSCORE(smoothed_signal)+    # 7. Return cross-sectional rank for stable long-only book holding
+    return RANK(final_signal)
```

