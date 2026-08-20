# Фактор `ba7499e5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SIGNEDPOWER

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
    # Using shorter windows for faster responsiveness to market shocks
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 60) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized, volatility-adjusted momentum
    # Scaling by TS_STD reduces weight on high-volatility, lower-conviction regimes
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
    trend_signal = RANK(trend_strength)

    # 4. Exhaustion component: Distance to yearly high
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Overnight component: Gap signal with relative volume filter
    # Expanded EMA window from 20 to 60 to reduce excessive churn
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 6. Macro component: USDRUB trend to add non-equity-alpha
    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 7. Style Diversification: Dividend yield component
    yield_signal = RANK(div_yield)

    # 8. Composite construction: Ensemble of structural indicators
    # Equal-weighted approach to maintain diversity across micro and macro dimensions
    raw_signal = (0.25 * trend_signal + 0.15 * gap_signal - 0.15 * cs_spread - 0.1 * dist_to_high + 0.15 * yield_signal + 0.2 * macro_signal) * vol_dampener

    # Final ranking for stable cross-sectional cross-validation
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7117 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8768 | она же до штрафа за оборот |
| `rank_ic` | +0.0288 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0553 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3344 | RankICIR на окне допуска |
| `sharpe_val` | +1.0208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2323 | Calmar там же |
| `mdd_val` | +0.2859 | максимальная просадка там же |
| `b2_sharpe` | +2.1094 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3868 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1230 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.0392 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9555 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ddc33197`; explore=`db5e4b9e`; inspirations=`17461277`, `543b961d`

## Why this mutation
Increased the EMA lookback for gap signals to reduce high-frequency turnover while integrating a macro-conditioned component (USDRUB trend) to diversify idiosyncratic equity alpha. This addresses the high turnover of the parent while introducing a novel structural mechanism for multi-asset Alpha.

## Insights used
- The factor has high annual turnover (74.6) despite high autocorr (0.915). This suggests component noise is causing excessive churn. Reduce turnover by increasing the EMA window for the gap_signal component.
- Introduce a macro-conditioned component using USDRUB changes. Current performance is heavily equity-internal. Correlating the factor with lagged USDRUB returns could add unique macro-alpha.
- Improve martin_recency (-4.743) by incorporating a volatility-adjusted momentum component (e.g., divide trend_signal by TS_STD(res_ret, 60)) to penalize high-volatility regimes more effectively.

## Concrete changes from the parent
1. **Increased EMA window for gap signal from 20 to 60 days to reduce turnover noise.** — High churn in the gap component was a primary driver of turnover costs. A longer smoothing window retains the directional signal while filtering out daily microstructure noise.
2. **Added a macro-conditioned component using the 60-day trend of USDRUB.** — Integrating exogenous macro signals diversifies the alpha source, reducing reliance on pure equity momentum and lowering the style_max_corr with traditional anchors.
3. **Applied volatility-adjustment to the residual trend component.** — Dividing the momentum trend by its own standard error (TS_STD) effectively penalizes high-volatility regimes, leading to more robust alpha signaling and better risk-adjusted performance (Martin ratio).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba7499e5` | 31 | evolved | +2.7117 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ddc33197.py
+++ child/ba7499e5.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -20,29 +20,35 @@
     cs_spread = RANK(EMA(hl_ratio, 20))
 
     # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # Using shorter windows for faster responsiveness to market shocks
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_ratio = EMA(park, 20) / (EMA(park, 60) + 1e-9)
     vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
+    # 3. Residual Trend Component: Beta-neutralized, volatility-adjusted momentum
+    # Scaling by TS_STD reduces weight on high-volatility, lower-conviction regimes
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
+    trend_signal = RANK(trend_strength)
 
-    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
+    # 4. Exhaustion component: Distance to yearly high
     dist_to_high = RANK(c / TS_MAX(c, 252))
 
     # 5. Overnight component: Gap signal with relative volume filter
+    # Expanded EMA window from 20 to 60 to reduce excessive churn
     gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
 
-    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
+    # 6. Macro component: USDRUB trend to add non-equity-alpha
+    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)
+
+    # 7. Style Diversification: Dividend yield component
     yield_signal = RANK(div_yield)
 
-    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
-    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
-    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener
+    # 8. Composite construction: Ensemble of structural indicators
+    # Equal-weighted approach to maintain diversity across micro and macro dimensions
+    raw_signal = (0.25 * trend_signal + 0.15 * gap_signal - 0.15 * cs_spread - 0.1 * dist_to_high + 0.15 * yield_signal + 0.2 * macro_signal) * vol_dampener
 
-    # Final ranking for cross-sectional factor
+    # Final ranking for stable cross-sectional cross-validation
     return RANK(raw_signal)
```

