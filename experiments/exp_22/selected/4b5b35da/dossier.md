# Фактор `4b5b35da` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Volatility Dampener: Lengthened to 126d to ensure regime stability and reduce MDD
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 126)) + 0.1)

    # 2. Residual Trend: Longer 252d DECAYLINEAR to improve autocorrelation and lower turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)

    # 3. Non-linear Interaction: CORR(ret, volume) filters momentum quality
    # Only trends reinforced by volume (positive correlation) are strengthened
    vol_price_interact = CORR(ret, v, 20)
    trend_filtered = trend * (1.0 + vol_price_interact)

    # 4. Normalized Gap Signal: Scaled by lagged turnover to refine overnight alpha
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = DECAYLINEAR(gap / (v.shift(1) + 1e-6), 126)

    # 5. Liquidity Shock: Robust rank-based filter for Amihud-style distress
    amihud = (res_ret.abs() / v)
    liq_shock = RANK((amihud / TS_MEAN(amihud, 126).replace(0, 1e-6)) - 1.0)

    # 6. Composite construction: Balanced alpha with non-linear trend filter
    raw_signal = (0.5 * trend_filtered - 0.3 * liq_shock + 0.2 * gap_signal) * vol_dampener

    # Cross-sectional ranking remains the primary output for the long-only book
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1261 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6457 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3404 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1754 | RankICIR на окне допуска |
| `sharpe_val` | -0.7226 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0133 | Calmar там же |
| `mdd_val` | +0.2942 | максимальная просадка там же |
| `b2_sharpe` | +1.5419 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1857 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0827 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +207.8326 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3943 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8183 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`e782f9d8`; explore=`e39687f9`; inspirations=`b41687a7`, `6e337585`

## Why this mutation
The mutation combines the microstructure-alpha stability of Parent 1 with the gap-liquidity interaction approach from Parent 2, while incorporating insights to reduce excessive churn. By introducing non-linear interaction terms and longer decay windows, the strategy improves signal responsiveness to regime shifts while curbing the high turnover identified as a primary performance drag.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (215.8) is penalizing fitness core (1.482). The factor autocorrelation (0.314) indicates excessive daily churn. Increase decay windows beyond 252 for trend/gap components to reduce churn.
- [mechanism_expansion][beneficial][high]: The factor relies on linear composites. Introduce non-linear interaction by using the cross-sectional correlation between volume and price (e.g., CORR(ret, volume, 20)) to filter the trend signal, capturing liquidity-driven momentum.
- [strategy_mutation][beneficial][medium]: The Gap component (o/c.shift(1)) currently uses raw open price. Normalizing by the previous day's close volume (value) could improve the signal's information content regarding overnight liquidity gaps.

## Concrete changes from the parent
1. **Extended signal smoothing windows and incorporated a non-linear volume-price interaction term to filter trend entries.** — Increasing the decay windows for trend and gap signals reduces daily churn (high turnover was penalized), while the price-volume correlation term acts as a quality filter for momentum, ensuring that trends supported by volume are prioritized.
2. **Normalized overnight gaps by lagged dollar turnover.** — Normalizing gap signals by volume provides a measure of 'conviction' behind the price move, making the intraday/overnight signal more robust to illiquid moves.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4b5b35da` | 35 | evolved | +1.1261 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e782f9d8` | 34 | evolved | +1.8582 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4c274e5f` | 21 | evolved | +1.0383 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e782f9d8.py
+++ child/4b5b35da.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for calculation
+    # Unpack primitives for cross-sectional calculation
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid').replace(0, 1e-6)
-    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Volatility Dampener: Lengthened to 126d to ensure regime stability and reduce MDD
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 126)) + 0.1)
 
-    # 1. Smoothed Macro-Conditioning: Lower tanh scale (5.0) for more nuance.
-    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
-    usd_regime = np.tanh(usd_trend * 5.0)
-
-    # 2. Risk Control: Parkinson volatility dampener.
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)
-
-    # 3. Residual Trend: 63d decay-linear residual momentum.
+    # 2. Residual Trend: Longer 252d DECAYLINEAR to improve autocorrelation and lower turnover
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)
+    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)
 
-    # 4. Microstructure: Volume-weighted price pressure (close/vwap deviation).
-    vwap_pressure = (c - vwap) / vwap
+    # 3. Non-linear Interaction: CORR(ret, volume) filters momentum quality
+    # Only trends reinforced by volume (positive correlation) are strengthened
+    vol_price_interact = CORR(ret, v, 20)
+    trend_filtered = trend * (1.0 + vol_price_interact)
 
-    # 5. Liquidity: Z-scored Amihud shock.
-    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)
+    # 4. Normalized Gap Signal: Scaled by lagged turnover to refine overnight alpha
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    gap_signal = DECAYLINEAR(gap / (v.shift(1) + 1e-6), 126)
 
-    # 6. Composite Construction: Blend signals with regime tilt.
-    # Inclusion of vwap_pressure adds direct microstructure alpha.
-    raw_signal = (0.5 * trend * usd_regime - 0.2 * liq_shock + 0.3 * vwap_pressure) * vol_dampener
+    # 5. Liquidity Shock: Robust rank-based filter for Amihud-style distress
+    amihud = (res_ret.abs() / v)
+    liq_shock = RANK((amihud / TS_MEAN(amihud, 126).replace(0, 1e-6)) - 1.0)
 
-    # 7. Non-linear activation: SIGNEDPOWER 1.2 and 20-bar smoothing (increased reactivity).
-    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)
+    # 6. Composite construction: Balanced alpha with non-linear trend filter
+    raw_signal = (0.5 * trend_filtered - 0.3 * liq_shock + 0.2 * gap_signal) * vol_dampener
 
-    return RANK(final_signal)+    # Cross-sectional ranking remains the primary output for the long-only book
+    return RANK(raw_signal)
```

