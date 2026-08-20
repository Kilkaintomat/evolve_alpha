# Фактор `5c9da624` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_STD, REGBETA, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Adjusted to 60d EMA to capture structural shifts instead of daily noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Residual Trend: Beta-neutral momentum using 120d window
    # Smoother lookback reduces turnover and captures persistent relative performance
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
    trend_signal = RANK(trend_strength)

    # 3. Liquidity-risk premium: Interaction of relative turnover and momentum
    # This captures the premium for holding stocks when trading volume spikes
    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
    liq_risk = RANK(turnover_ratio * trend_strength)

    # 4. Overnight gap signal: Capture panic-selling reversals
    # Uses 60d windows for stability, filters by volume sentiment
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 5. Macro/Style components: USDRUB trend and Dividend Yield
    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)
    yield_signal = RANK(div_yield)

    # 6. Final signal construction: Ensemble for stability
    # Weights balanced to emphasize trend and risk-premium while damping microstructure noise
    raw_signal = (0.35 * trend_signal + 0.2 * liq_risk + 0.15 * macro_signal + 0.1 * yield_signal + 0.1 * gap_signal - 0.1 * cs_spread)

    # Final ranking with DECAYLINEAR to ensure smooth decay of information
    return RANK(DECAYLINEAR(raw_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.0269 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0504 | она же до штрафа за оборот |
| `rank_ic` | +0.0405 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6474 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2567 | RankICIR на окне допуска |
| `sharpe_val` | +0.8908 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1400 | Calmar там же |
| `mdd_val` | +0.2862 | максимальная просадка там же |
| `b2_sharpe` | +2.2009 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3908 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1222 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.4043 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8132 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e0fff426`; explore=`ba7499e5`; inspirations=`0ce3c517`, `327c0a0e`

## Why this mutation
I am introducing a liquidity-sensitive microstructure factor using turnover-relative momentum to diversify the alpha signals, and increasing smoothing windows (DECAYLINEAR/EMA) to reduce high signal turnover and volatility noise. This hybrid approach preserves robust structural components while addressing the identified bottleneck in signal autocorrelation and consistency.

## Insights used
- [turnover_optimization][beneficial][high]
- [new_mechanism][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing windows for trend and microstructure components (120d/60d) to improve rank stability and reduce turnover.** — High turnover (66.0) currently penalizes fitness. Extending lookbacks to 60-120 days aligns the factor with longer-term structural trends, reducing churn and improving the RankICIR.
2. **Introduced a relative-turnover interaction with residual momentum as an explicit liquidity-risk premium factor.** — Existing factors are nearing saturation. Interacting turnover (volume/mean_volume) with momentum captures the 'liquidity-risk' anomaly, providing a new, uncorrelated alpha source to supplement index-level trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5c9da624` | 32 | evolved | +4.0269 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e0fff426` | 31 | evolved | +2.1777 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `db5e4b9e` | 30 | evolved | +1.7678 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3b9dce41` | 23 | evolved | +1.7921 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `742f8149` | 22 | evolved | +3.6260 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e0fff426.py
+++ child/5c9da624.py
@@ -1,41 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_MEAN, DELTA, REGBETA, DECAYLINEAR
+from helper import RANK, EMA, TS_MEAN, TS_STD, REGBETA, DECAYLINEAR, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for vectorised processing
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Beta-neutral residual return with adaptive 60d estimation to catch regime shifts
-    beta = REGBETA(ret, mkt, 60).shift(1)
-    res_ret = ret - beta * mkt
-    
-    # 2. Microstructure friction: Parkinson range vol / VWAP deviation
-    # Parkinson range captures intraday volatility better than simple price diffs
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    pressure = (vwap - c) / (c + 1e-9)
-    vol_scaling = (park / (park.rolling(20).mean() + 1e-9))
-    friction = pressure * vol_scaling
-    
-    # 3. Macro Regime Filter (USDRUB) using sigmoid mapping for continuity
-    usd_delta = TS_MEAN(DELTA(np.log(usdrub), 1), 60)
-    macro_weight = 1.0 / (1.0 + np.exp(-10.0 * usd_delta))
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Adjusted to 60d EMA to capture structural shifts instead of daily noise
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 4. Momentum Component: 40-day trend of residual returns
-    trend = EMA(res_ret, 40)
+    # 2. Residual Trend: Beta-neutral momentum using 120d window
+    # Smoother lookback reduces turnover and captures persistent relative performance
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
+    trend_signal = RANK(trend_strength)
 
-    # 5. Composite signal: Combine momentum and volatility-adjusted friction
-    raw_alpha = macro_weight * (0.6 * trend + 0.4 * friction)
+    # 3. Liquidity-risk premium: Interaction of relative turnover and momentum
+    # This captures the premium for holding stocks when trading volume spikes
+    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    liq_risk = RANK(turnover_ratio * trend_strength)
 
-    # 6. Final Ranking: Use 15d DECAYLINEAR to improve stability and reduce turnover
-    # This balances responsiveness with the need for lower churn to maximize net fitness
-    return RANK(DECAYLINEAR(raw_alpha, 15))+    # 4. Overnight gap signal: Capture panic-selling reversals
+    # Uses 60d windows for stability, filters by volume sentiment
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
+
+    # 5. Macro/Style components: USDRUB trend and Dividend Yield
+    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)
+    yield_signal = RANK(div_yield)
+
+    # 6. Final signal construction: Ensemble for stability
+    # Weights balanced to emphasize trend and risk-premium while damping microstructure noise
+    raw_signal = (0.35 * trend_signal + 0.2 * liq_risk + 0.15 * macro_signal + 0.1 * yield_signal + 0.1 * gap_signal - 0.1 * cs_spread)
+
+    # Final ranking with DECAYLINEAR to ensure smooth decay of information
+    return RANK(DECAYLINEAR(raw_signal, 40))
```

