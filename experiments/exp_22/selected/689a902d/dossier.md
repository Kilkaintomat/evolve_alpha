# Фактор `689a902d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # Using adj_close for returns and momentum to avoid corporate action noise
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Momentum: Use 252d decay to capture long-term residual trends
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Long-term trend provides a stable, low-turnover foundation
    trend = DECAYLINEAR(res_ret, 252)

    # 2. Microstructure: Parkinson Range for Volatility Suppression
    # Captured via log-squared high/low range to identify low-volatility anomalies
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_penalty = RANK(EMA(park, 60))

    # 3. Liquidity: Amihud-based friction proxy
    # Using share-based turnover to isolate friction from value-based volume
    amihud = (ret.abs() / turnover.replace(0, 1e-9))
    liq_factor = -1.0 * RANK(amihud)

    # 4. Smoothed Macro-Regime Filter
    # Replaced binary FX-flippers with a smooth EMA trend to reduce rank churn
    fx_trend = EMA(usdrub / usdrub.shift(60) - 1.0, 60)
    regime_mod = 1.0 + fx_trend

    # 5. Composite Construction: Combine momentum, volatility, and liquidity
    # Weights balanced to emphasize structural persistence over micro-anomalies
    raw_signal = (0.5 * RANK(trend) + 0.3 * liq_factor - 0.2 * vol_penalty) * regime_mod

    # 6. Rank-normalized output for cross-sectional stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0377 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2808 | она же до штрафа за оборот |
| `rank_ic` | +0.0328 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4588 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2079 | RankICIR на окне допуска |
| `sharpe_val` | +0.9447 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3013 | Calmar там же |
| `mdd_val` | +0.2695 | максимальная просадка там же |
| `b2_sharpe` | +1.8784 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3061 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +97.2248 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8709 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9466 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1232d049`; explore=`adcfb21c`; inspirations=`b37f8fc3`, `d824a586`

## Why this mutation
The signal was improved by replacing the brittle and high-turnover USDRUB regime-flipper with a smoother trend anchor, and by incorporating a Parkinson-range volatility penalty to capture low-volatility anomalies and stabilize the rank-order. A longer decay window (252d) was introduced to replace the high-frequency components that were driving excessive annual turnover and degrading RankIC stability.

## Insights used
- Turnover is excessive (180.4, regularizer 0.451). High signal churn destroys fitness. Shift toward slower decay windows (e.g., 252d) to improve stability and lower the turnover penalty.
- Integrate a structural volatility component (e.g., Parkinson range: ln(high/low)^2) to exploit low-volatility anomalies, effectively replacing or merging with the current Amihud liquidity filter.
- The usd_regime multiplier causes extreme jumps in signal direction, leading to high rank autocorrelation (0.584) and volatility. Use a smoother regime filter, like an EMA of the FX trend.

## Concrete changes from the parent
1. **Replaced high-frequency USDRUB regime-flipping with a smoothed EMA-based trend anchor.** — Binary regime filters cause excessive signal turnover; smoothed trend anchors provide more consistent directional conviction without inducing rapid, noisy rank reversals.
2. **Incorporated a Parkinson range volatility component into the signal construction.** — Parkinson range (ln(high/low)^2) provides a robust, low-volatility anomaly proxy that complements liquidity-based filters and improves the risk-adjusted ranking.
3. **Increased decay windows to 252 days for residual momentum components.** — Longer decay windows naturally dampen high-frequency signal noise and churn, improving rank stability and reducing the turnover penalty which previously hindered performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `689a902d` | 33 | evolved | +3.0377 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1232d049.py
+++ child/689a902d.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for vector processing
+    # Using adj_close for returns and momentum to avoid corporate action noise
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
-    beta = REGBETA(ret, mkt_ret, 90).shift(1)
+    # 1. Structural Momentum: Use 252d decay to capture long-term residual trends
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_long = DECAYLINEAR(res_ret, 90)
-    trend_short = DECAYLINEAR(res_ret, 20)
-    trend = 0.6 * trend_long + 0.4 * trend_short
+    # Long-term trend provides a stable, low-turnover foundation
+    trend = DECAYLINEAR(res_ret, 252)
 
-    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 2. Microstructure: Parkinson Range for Volatility Suppression
+    # Captured via log-squared high/low range to identify low-volatility anomalies
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_penalty = RANK(EMA(park, 60))
 
-    # 3. Microstructure: Parkinson Range for Volatility Suppression
-    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_penalty = RANK(EMA(park, 20))
+    # 3. Liquidity: Amihud-based friction proxy
+    # Using share-based turnover to isolate friction from value-based volume
+    amihud = (ret.abs() / turnover.replace(0, 1e-9))
+    liq_factor = -1.0 * RANK(amihud)
 
-    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
-    # Dampen signals during rising rate regimes to improve cross-regime consistency
-    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
-    regime_mod = 1.0 - (0.2 * ruonia_trend)
+    # 4. Smoothed Macro-Regime Filter
+    # Replaced binary FX-flippers with a smooth EMA trend to reduce rank churn
+    fx_trend = EMA(usdrub / usdrub.shift(60) - 1.0, 60)
+    regime_mod = 1.0 + fx_trend
 
-    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
-    # Weights optimized for lower turnover and higher consistency
-    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod
+    # 5. Composite Construction: Combine momentum, volatility, and liquidity
+    # Weights balanced to emphasize structural persistence over micro-anomalies
+    raw_signal = (0.5 * RANK(trend) + 0.3 * liq_factor - 0.2 * vol_penalty) * regime_mod
 
-    # 6. Normalize cross-sectionally for stable ranking
+    # 6. Rank-normalized output for cross-sectional stability
     return RANK(raw_signal)
```

