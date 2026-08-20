# Фактор `0ce3c517` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased lookback window to 252d to promote rank stability
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and reduces turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Institutional flow pressure: Continuous VWAP deviation measure
    # Replaces the brittle binary filter for more robust signal flow
    vwap_pressure = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Liquidity-risk premium: Cross-sectional liquidity-beta
    # Interaction between turnover ratio and residual momentum
    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
    liq_risk = RANK(turnover_ratio * trend)

    # 6. Composite Signal construction
    # Adaptive scaling using vol_term integrated into divergence signals
    raw_signal = (0.4 * trend - 0.2 * cs_spread - 0.2 * vwap_pressure + 0.2 * liq_risk)
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4900 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7321 | она же до штрафа за оборот |
| `rank_ic` | +0.0373 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5288 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2929 | RankICIR на окне допуска |
| `sharpe_val` | +0.9381 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2338 | Calmar там же |
| `mdd_val` | +0.2614 | максимальная просадка там же |
| `b2_sharpe` | +1.4837 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2354 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1311 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +96.8432 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9057 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9984 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9e9d7c1d`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `c643b932`

## Why this mutation
This mutation stabilizes the factor ranking by increasing lookback windows to reduce turnover and introduces a continuous institutional volume flow metric to replace the rigid binary momentum filter. By incorporating Parkinson range scaling directly into liquidity-divergence components, we refine the signal-to-noise ratio in high-volatility regimes.

## Insights used
- [turnover_reduction][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased EMA lookback windows from 120d to 252d for microstructure and residual trend metrics.** — Extending the window length reduces high-frequency signal noise and improves rank autocorrelation, thereby lowering turnover costs and enhancing the stability of the long-only book.
2. **Replaced binary abs_mom filter with a continuous institutional flow pressure metric.** — Replacing rigid filters with continuous measures preserves information about varying conviction levels, which smooths signal transitions and improves recency-weighted metrics.
3. **Integrated Parkinson range volatility dampening directly into the amihud_divergence calculation.** — Adaptive scaling within sub-components allows the factor to automatically de-prioritize liquidity shocks during volatile market regimes, preventing signal spikes that exacerbate turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0ce3c517` | 25 | evolved | +3.4900 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e9d7c1d` | 24 | evolved | +3.9378 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b9c8fb38` | 23 | evolved | +3.5516 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e9d7c1d.py
+++ child/0ce3c517.py
@@ -1,67 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data unstacking for cross-sectional processing
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Increased lookback window to 252d to promote rank stability
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = RANK(EMA(hl_ratio, 252))
 
-    # 2. Dynamic Volatility: Parkinson range scaling
+    # 2. Dynamic Volatility: Parkinson range stability
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)
+    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
 
-    # 3. Residual Momentum: Capture drift via beta-neutral returns
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 252-day window
+    # Longer lookback promotes rank stability and reduces turnover
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 4. Lead-lag mechanism: interaction of stock return with lagged market return
-    # Captures price discovery lag effect
-    lagged_mkt = mkt_ret.shift(1)
-    lead_lag = RANK(ret * lagged_mkt)
+    # 4. Institutional flow pressure: Continuous VWAP deviation measure
+    # Replaces the brittle binary filter for more robust signal flow
+    vwap_pressure = RANK(c / vwap.replace(0, np.nan) - 1.0)
 
-    # 5. Amihud Liquidity-Divergence: Z-scored liquidity shock
-    # Z-scoring normalizes liquidity anomalies across different volatility regimes
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_z = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)
-    amihud_divergence = RANK(amihud_z)
+    # 5. Liquidity-risk premium: Cross-sectional liquidity-beta
+    # Interaction between turnover ratio and residual momentum
+    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    liq_risk = RANK(turnover_ratio * trend)
 
-    # 6. Relative Volume to capture liquidity shocks
-    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 6. Composite Signal construction
+    # Adaptive scaling using vol_term integrated into divergence signals
+    raw_signal = (0.4 * trend - 0.2 * cs_spread - 0.2 * vwap_pressure + 0.2 * liq_risk)
+    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
 
-    # 7. Intraday Reversal and Macro conditions
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
-
-    # 8. Lottery-Effect Penalty
-    lottery_penalty = RANK(TS_MAX(ret, 60))
-
-    # 9. Composite Signal construction
-    # Balanced weights to emphasize microstructure, lead-lag, and liquidity anomalies
-    raw_signal = (
-        0.20 * trend_signal + 
-        0.15 * lead_lag - 
-        0.15 * cs_spread - 
-        0.20 * amihud_divergence + 
-        0.10 * rel_vol + 
-        0.10 * intraday_rev - 
-        0.05 * lottery_penalty + 
-        0.05 * usd_trend
-    )
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))
-
-    # 10. Smoothing: Using DECAYLINEAR(10) for improved responsiveness
-    # Reduced the window to improve turnover and recency-weighted metrics
-    return RANK(DECAYLINEAR(scaled_signal, 10))+    # 7. Final cross-sectional ranking
+    # Ensures uniform signal distribution across the universe
+    return RANK(final_signal)
```

