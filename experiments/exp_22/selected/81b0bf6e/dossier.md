# Фактор `81b0bf6e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Improved liquidity friction
    # Amihud liquidity measure: price impact per unit of volume
    amihud = RANK(abs(ret) / (vol.replace(0, 1e-9) + 1e-9))
    cs_spread = RANK(EMA((np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0)), 10))
    micro_signal = 0.6 * amihud + 0.4 * cs_spread

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Using slope instead of level to capture velocity
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # SLOPE_T captures the persistence of the residual trend
    trend_signal = RANK(SLOPE_T(res_ret, 40))

    # 4. Overnight component
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Lottery-Effect Penalty: Expanded window to 40 days for sustained effects
    lottery_penalty = RANK(TS_MAX(ret, 40))

    # 6. Composite construction
    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal - 0.2 * micro_signal - 0.2 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: DECAYLINEAR(40) to preserve signal over the information horizon while curbing turnover
    return RANK(DECAYLINEAR(raw_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8582 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9034 | она же до штрафа за оборот |
| `rank_ic` | +0.0190 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0815 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1965 | RankICIR на окне допуска |
| `sharpe_val` | +0.4849 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8702 | Calmar там же |
| `mdd_val` | +0.2589 | максимальная просадка там же |
| `b2_sharpe` | +0.2005 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0252 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0921 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.0834 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9956 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9916 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b97ea609`; explore=`407b1085`; inspirations=`2d829e38`, `4823b4ba`

## Why this mutation
The factor currently suffers from high autocorrelation (0.977) and style crowding. I will introduce an Amihud-like liquidity-risk measure and transition the residual trend to a slope-based indicator (SLOPE_T) to improve signal quality, while balancing responsiveness with a 40-bar decay window to reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor suffers from high factor_autocorr_raw (0.977) and style_max_corr (0.839), indicating it is a slow-moving clone of momentum/volatility factors.
- [policy_bias_optimization][beneficial][medium]: The residual trend (40-bar EMA) is highly correlated with style anchors. Replace the simple EMA with a slope-based trend indicator (SLOPE_T) to improve signal quality.
- [mechanism_expansion][beneficial][high]: Current microstructure signals (CS spread, relative volume) are static. Introduce a dynamic Amihud liquidity measure.

## Concrete changes from the parent
1. **Replaced the EMA-based residual trend with a SLOPE_T-based trend indicator to improve signal quality and reduce library crowding.** — SLOPE_T captures the directional velocity of residuals rather than just the level, which is less prone to the slow, momentum-like smoothing that contributes to high style correlation.
2. **Introduced a dynamic Amihud-inspired liquidity risk component (absolute return divided by volume).** — Incorporating an Amihud-style liquidity measure adds a microstructure-based anomaly that is distinct from existing momentum/reversal styles, helping lower style_max_corr.
3. **Adjusted the lottery penalty window from 5 to 40 days to better capture sustained lottery-pumping effects.** — Aligning the lottery penalty window with the residual trend information horizon ensures that speculative junk is filtered based on sustained pump behavior rather than short-lived spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `81b0bf6e` | 19 | evolved | +1.8582 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b97ea609.py
+++ child/81b0bf6e.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -12,33 +12,33 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    daily_ret = panel['ret'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    # 1. Microstructure: Improved liquidity friction
+    # Amihud liquidity measure: price impact per unit of volume
+    amihud = RANK(abs(ret) / (vol.replace(0, 1e-9) + 1e-9))
+    cs_spread = RANK(EMA((np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0)), 10))
+    micro_signal = 0.6 * amihud + 0.4 * cs_spread
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
-    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    # 2. Dynamic Volatility Term Structure
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component: Normalized by rolling volatility
+    # 3. Residual Trend Component: Using slope instead of level to capture velocity
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    # SLOPE_T captures the persistence of the residual trend
+    trend_signal = RANK(SLOPE_T(res_ret, 40))
 
-    # 4. Lottery Effect Penalty: Recent max returns to filter volatile junk
-    # High max returns often signal speculative bubbles/underperformance
-    lottery_penalty = RANK(TS_MAX(daily_ret, 5))
+    # 4. Overnight component
+    gap = (o / c.shift(1)) - 1.0
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap) * RANK(rel_vol)
 
-    # 5. Non-linear Volatility-Volume interaction to diversify style
-    # Interaction term creates a non-canonical anomaly
-    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Lottery-Effect Penalty: Expanded window to 40 days for sustained effects
+    lottery_penalty = RANK(TS_MAX(ret, 40))
 
-    # 6. Composite construction: combine signals with dynamic filtering
-    # Weight reduction on trend_signal to lower momentum correlation
-    raw_signal = (0.3 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 6. Composite construction
+    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal - 0.2 * micro_signal - 0.2 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
 
-    # 7. Smoothing: Faster decay window (EMA 8) to improve responsiveness,
-    # which helps lower the autocorrelation of the final ranking.
-    return RANK(EMA(raw_signal, 8))+    # 7. Smoothing: DECAYLINEAR(40) to preserve signal over the information horizon while curbing turnover
+    return RANK(DECAYLINEAR(raw_signal, 40))
```

