# Фактор `af400579` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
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
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    daily_ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
    park = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-1)

    # 3. Residual Trend Component: Normalized by rolling volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Macro-conditional tilt: captures regime changes in FX
    usd_trend = (usdrub - usdrub.shift(40)) / (usdrub.shift(40) + 1e-9)
    macro_tilt = RANK(EMA(usd_trend, 20))

    # 5. Lottery Effect Penalty: Intensified penalty on high-frequency max returns
    lottery_penalty = RANK(TS_MAX(daily_ret, 5))

    # 6. Non-linear Volatility-Volume interaction
    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / (TS_MEAN(vol, 60) + 1e-9)))

    # 7. Composite construction: integrate macro-tilt and strengthened lottery penalty
    # Weights adjusted to favor macro-consistency and speculative junk filtering
    raw_signal = (0.25 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.4 * lottery_penalty + 0.15 * macro_tilt) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced EMA window to 5 days to increase responsiveness and lower autocorrelation
    return RANK(EMA(raw_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9711 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1236 | она же до штрафа за оборот |
| `rank_ic` | +0.0312 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4674 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3426 | RankICIR на окне допуска |
| `sharpe_val` | +1.0882 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4959 | Calmar там же |
| `mdd_val` | +0.2407 | максимальная просадка там же |
| `b2_sharpe` | +1.5546 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2478 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1031 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.9799 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9542 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b97ea609`; explore=`4823b4ba`; inspirations=`407b1085`, `25ed0dec`

## Why this mutation
Increased signal responsiveness by reducing smoothing, while introducing a macro-conditioning mechanism (USDRUB trend) to capture regime-switching performance as suggested by the beneficial insights. The lottery penalty weight was intensified to better filter speculative junk, and the component weighting was adjusted to dampen style correlation.

## Insights used
- Factor autocorrelation is 0.975 (too high/slow). The EMA(raw_signal, 8) smoothing is too aggressive, suppressing signal agility. Reduce smoothing window to improve responsiveness and lower turnover penalty.
- Lottery penalty (TS_MAX(daily_ret, 5)) is currently weighted with -0.3. Increasing this negative weight can further penalize high-vol junk, effectively filtering stocks prone to underperformance.
- Introduce a macro-tilt mechanism by incorporating USDRUB or Brent returns. Current residual trend signal only accounts for market beta; conditioning this on macro-context could improve regime-switching performance.

## Concrete changes from the parent
1. **Increased the negative weighting of the lottery penalty and incorporated a macro-trend filter for regime-aware signal conditioning.** — Increasing the lottery penalty helps filter out volatile, speculative stocks more aggressively. Adding a trend of USDRUB allows the alpha to tilt towards macro-sensitive stocks, improving consistency across market phases.
2. **Reduced the final smoothing window and refactored the term-structure denominator for numerical stability.** — Shortening the EMA smoothing window improves responsiveness and lowers autocorrelation, essential for reducing turnover costs. Applying a small additive offset to the denominator prevents noise amplification during low-volality regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `af400579` | 19 | evolved | +2.9711 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b97ea609.py
+++ child/af400579.py
@@ -6,39 +6,40 @@
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     daily_ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    hl_ratio = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 10))
 
     # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
-    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    park = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-1)
 
     # 3. Residual Trend Component: Normalized by rolling volatility
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
     trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
 
-    # 4. Lottery Effect Penalty: Recent max returns to filter volatile junk
-    # High max returns often signal speculative bubbles/underperformance
+    # 4. Macro-conditional tilt: captures regime changes in FX
+    usd_trend = (usdrub - usdrub.shift(40)) / (usdrub.shift(40) + 1e-9)
+    macro_tilt = RANK(EMA(usd_trend, 20))
+
+    # 5. Lottery Effect Penalty: Intensified penalty on high-frequency max returns
     lottery_penalty = RANK(TS_MAX(daily_ret, 5))
 
-    # 5. Non-linear Volatility-Volume interaction to diversify style
-    # Interaction term creates a non-canonical anomaly
-    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 6. Non-linear Volatility-Volume interaction
+    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / (TS_MEAN(vol, 60) + 1e-9)))
 
-    # 6. Composite construction: combine signals with dynamic filtering
-    # Weight reduction on trend_signal to lower momentum correlation
-    raw_signal = (0.3 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 7. Composite construction: integrate macro-tilt and strengthened lottery penalty
+    # Weights adjusted to favor macro-consistency and speculative junk filtering
+    raw_signal = (0.25 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.4 * lottery_penalty + 0.15 * macro_tilt) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
 
-    # 7. Smoothing: Faster decay window (EMA 8) to improve responsiveness,
-    # which helps lower the autocorrelation of the final ranking.
-    return RANK(EMA(raw_signal, 8))+    # 8. Smoothing: Reduced EMA window to 5 days to increase responsiveness and lower autocorrelation
+    return RANK(EMA(raw_signal, 5))
```

