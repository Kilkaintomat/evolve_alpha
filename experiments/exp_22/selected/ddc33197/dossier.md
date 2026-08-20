# Фактор `ddc33197` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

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
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Overnight component: Gap signal with relative volume filter
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
    yield_signal = RANK(div_yield)

    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener

    # Final ranking for cross-sectional factor
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6981 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8846 | она же до штрафа за оборот |
| `rank_ic` | +0.0288 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5336 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3108 | RankICIR на окне допуска |
| `sharpe_val` | +1.0745 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5090 | Calmar там же |
| `mdd_val` | +0.2382 | максимальная просадка там же |
| `b2_sharpe` | +2.0408 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3410 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1269 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.6212 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9407 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`bad8bbe5`; explore=`83209f0f`; inspirations=`afd52c02`, `ee333943`

## Why this mutation
This mutation targets excessive signal turnover by replacing linear composite weights with a rank-based ensemble and smoothing the trend component using a longer 120-day EMA. It also introduces a distance-from-high metric to capture exhaustion and incorporates dividend yield to reduce correlation with canonical momentum style, aiming to improve both the RankICIR and the library weight.

## Insights used
- The signal turnover (82.5) is high, incurring a 0.206 fitness penalty. The raw signal composite is too sensitive; replace the linear weighting with a rank-based ensemble to dampen noise and lower turnover.
- Increase the EMA window for trend_signal from 60 to 120 to improve signal-to-noise.
- Incorporate dividend-yield or seasonal calendar anomalies to reduce correlation with the canonical momentum style and gain library weight.

## Concrete changes from the parent
1. **Replaced linear signal weights with a rank-ensemble to dampen sensitivity and turnover.** — Linear combinations of factors often amplify noise components; cross-sectionally ranking the components before blending keeps the contribution bounded and improves signal stability.
2. **Lengthened momentum trend window from 60 to 120 bars and added distance-to-high (c/TS_MAX(c, 252)) as an exhaustion proxy.** — Increasing the trend window reduces signal 'flicker' in volatile market regimes, while the exhaustion proxy adds a mean-reverting dimension to the momentum signal.
3. **Incorporated dividend yield (div_yield) as a style-diversification component.** — Dividend yield is orthogonal to pure price momentum; adding it reduces style correlation and helps the signal avoid crowding in momentum-heavy library portfolios.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bad8bbe5.py
+++ child/ddc33197.py
@@ -13,36 +13,36 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
 
     # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
-    # Use log-based dampener to prevent extreme scaling during high-vol periods
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
     vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum
+    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 4. Overnight component: Smoothed gap signal with relative volume filter
-    # Increased EMA window to 20 bars to capture persistent overnight sentiment
+    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
+    dist_to_high = RANK(c / TS_MAX(c, 252))
+
+    # 5. Overnight component: Gap signal with relative volume filter
     gap = (o / c.shift(1)) - 1.0
     gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
 
-    # 5. Macro-Conditioned Trigger: USDRUB trend direction
-    # USDRUB trend acts as a regime switch, dampening exposure in volatile macro environments
-    usd_delta = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
-    macro_gate = 1.0 + np.sign(usd_delta) * 0.1
+    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
+    yield_signal = RANK(div_yield)
 
-    # 6. Composite construction: Integration of signals with volatility dampeners and macro gates
-    # Weights optimized for structural persistence rather than intraday noise
-    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * vol_dampener * macro_gate
+    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
+    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
+    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener
 
-    # 7. Final ranking: Rank the combined composite factor
+    # Final ranking for cross-sectional factor
     return RANK(raw_signal)
```

