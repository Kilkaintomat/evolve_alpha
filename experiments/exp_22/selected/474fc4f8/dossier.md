# Фактор `474fc4f8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend for regime adaptation
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0)

    # 2. Risk Control: Parkinson volatility term-structure to detect regime shifts
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_10 = EMA(park, 10)
    park_60 = EMA(park, 60)
    vol_dampener = 1.0 / (1.0 + (park_10 / (park_60 + 1e-9)))

    # 3. Residual Trend: 126d decay-linear residual momentum for persistent alpha
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)

    # 4. Dividend Seasonality: Yield relative to 252d rolling mean
    div_season = (dy / (TS_MEAN(dy, 252) + 1e-9)) - 1.0

    # 5. Microstructure: Volume-weighted price pressure (close/vwap deviation)
    vwap_pressure = (c - vwap) / vwap

    # 6. Liquidity: Volatility-adjusted Amihud shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 60)) / (TS_STD(amihud, 60) + 1e-9)

    # 7. Composite Construction: Blend signals with regime and seasonality tilts
    raw_signal = (0.4 * trend * usd_regime - 0.2 * liq_shock + 0.2 * vwap_pressure + 0.2 * div_season) * vol_dampener

    # 8. Non-linear activation: Smoothing via 45-period DECAYLINEAR to reduce churn
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 45), 1.2)

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5229 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5431 | она же до штрафа за оборот |
| `rank_ic` | +0.0054 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0877 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1963 | RankICIR на окне допуска |
| `sharpe_val` | +0.2491 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4687 | Calmar там же |
| `mdd_val` | +0.3795 | максимальная просадка там же |
| `b2_sharpe` | +0.6192 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0755 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0021 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.0950 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9972 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9172 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`999d9ee1`; explore=`6e96a7c1`; inspirations=`5c9da624`, `6c934ec5`

## Why this mutation
I am combining the robust residual momentum framework with a newly integrated dividend-yield seasonality adjustment to capture pre-dividend price movements, as suggested by mechanism_expansion insights. To address the turnover and stability issues observed in the lineage, I am replacing the aggressive 20-bar dampening with a more stable Parkinson-range term structure and smoothing the final signal with a slower decay window.

## Insights used
- turnover_reduction
- mechanism_expansion
- volatility_tuning

## Concrete changes from the parent
1. **Integrated dividend-yield relative to its 252-day rolling mean to capture pre-dividend seasonality.** — Dividend-related price patterns are often overlooked by momentum-based strategies; adding this component provides an orthogonal alpha source that can improve IC stability.
2. **Replaced the 20-bar Parkinson volatility dampener with a term-structure ratio of short-term (10d) vs. long-term (60d) Parkinson range.** — Volatility term structures are more effective at detecting regime transitions than simple spikes; this helps scale factor exposure more intelligently and reduces noise-driven turnover.
3. **Increased the final signal smoothing window from 20 to 45 periods using DECAYLINEAR.** — The lineage shows consistently high signal turnover (59.7); increasing the smoothing window directly targets the 0.906 factor autocorrelation to improve the fitness-to-turnover ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `474fc4f8` | 36 | evolved | +0.5229 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `999d9ee1` | 35 | evolved | +2.0792 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95155c67` | 34 | evolved | +1.8094 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/999d9ee1.py
+++ child/474fc4f8.py
@@ -4,40 +4,46 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstack primitives for calculation
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid').replace(0, 1e-6)
+    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
 
-    # 1. Continuous Macro-Conditioning: Use tanh of 60d trend to smooth regime transitions.
+    # 1. Macro-Conditioning: Smoothed FX trend for regime adaptation
     usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
-    usd_regime = np.tanh(usd_trend * 10.0)
+    usd_regime = np.tanh(usd_trend * 5.0)
 
-    # 2. Risk Control: Parkinson range volatility dampener, window 30d for faster responsiveness.
-    # Dampens signal in high-volatility regimes to avoid noisy outliers.
+    # 2. Risk Control: Parkinson volatility term-structure to detect regime shifts
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)
+    park_10 = EMA(park, 10)
+    park_60 = EMA(park, 60)
+    vol_dampener = 1.0 / (1.0 + (park_10 / (park_60 + 1e-9)))
 
-    # 3. Residual Trend: 126d decay-linear residual momentum.
-    # Increased window to 126 to improve persistence and decrease turnover.
+    # 3. Residual Trend: 126d decay-linear residual momentum for persistent alpha
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)
 
-    # 4. Liquidity: Amihud liquidity shock to capture trading friction.
-    # Using 126d TS_MEAN to improve stability of the liquidity baseline.
+    # 4. Dividend Seasonality: Yield relative to 252d rolling mean
+    div_season = (dy / (TS_MEAN(dy, 252) + 1e-9)) - 1.0
+
+    # 5. Microstructure: Volume-weighted price pressure (close/vwap deviation)
+    vwap_pressure = (c - vwap) / vwap
+
+    # 6. Liquidity: Volatility-adjusted Amihud shock
     amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 63) + 1e-9)
+    liq_shock = (amihud - TS_MEAN(amihud, 60)) / (TS_STD(amihud, 60) + 1e-9)
 
-    # 5. Composite Construction: Blend trend and liquidity with regime tilt.
-    raw_signal = (0.7 * trend * usd_regime - 0.3 * liq_shock) * vol_dampener
+    # 7. Composite Construction: Blend signals with regime and seasonality tilts
+    raw_signal = (0.4 * trend * usd_regime - 0.2 * liq_shock + 0.2 * vwap_pressure + 0.2 * div_season) * vol_dampener
 
-    # 6. Non-linear activation: Softened exponent 1.4 to amplify tails without excessive noise.
-    # Using 20-bar DECAYLINEAR smoothing to reduce churn while keeping the signal responsive.
-    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.4)
+    # 8. Non-linear activation: Smoothing via 45-period DECAYLINEAR to reduce churn
+    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 45), 1.2)
 
     return RANK(final_signal)
```

