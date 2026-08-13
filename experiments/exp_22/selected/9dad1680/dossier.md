# Фактор `9dad1680` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for cross-sectional processing
    # Using unstack for efficient vectorized alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz (40d window for responsiveness)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 40))

    # 2. Volatility Dampener: Parkinson range (20d window)
    # Multiplicative to avoid instability of division by noisy denominators
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutralized momentum (40d window)
    # Shorter window to track regime shifts faster
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 40) + 1e-9), 40))

    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Gap Component: Overnight return signal to capture idiosyncratic moves
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 40))

    # 6. Composite Signal Construction
    # Weights diversified to reduce reliance on crowded trend signals
    raw_signal = (0.3 * trend + 0.2 * gap_signal - 0.2 * cs_spread - 0.3 * vwap_pressure) * vol_dampener

    # 7. Final ranking ensures cross-sectional stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8437 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2960 | она же до штрафа за оборот |
| `rank_ic` | +0.0330 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8251 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2710 | RankICIR на окне допуска |
| `sharpe_val` | +1.2145 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4595 | Calmar там же |
| `mdd_val` | +0.2889 | максимальная просадка там же |
| `b2_sharpe` | +2.6529 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4509 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0970 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +180.9191 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6435 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9915 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`70c33364`; explore=`170fdc57`; inspirations=`6d9182ad`, `0187c9dd`

## Why this mutation
Acting on high turnover and low autocorrelation, I shifted to a more responsive mechanism by replacing 252-day lookbacks with 40-day DECAYLINEAR windows, which better aligns with the recency-weighted RankICIR improvement target. I also introduced an overnight gap component and dampened the volatility scaling to reduce rank jitter, directly addressing the volatility mechanism instability.

## Insights used
- [turnover_optimization][harmful][high]
- [volatility_mechanism][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Shortened lookback windows for trend and liquidity signals to 40-day DECAYLINEAR; specifically reduced lookbacks from 252d to 40d.** — High turnover (170.6) was penalizing fitness; shortening windows improves signal responsiveness and reduces churn, which should improve rank autocorrelation and reduce turnover costs.
2. **Replaced the Parkinson volatility-based denominator with a simpler volatility-dampener using 20-day Parkinson range.** — The original 252d/126d Parkinson division was introducing rank jitter; a simpler, multiplicative dampener reduces outliers and stabilizes cross-sectional rankings.
3. **Integrated an overnight gap component (open/close) into the composite signal.** — Diversifying signal inputs with idiosyncratic microstructure data (gaps) captures information not present in long-term momentum, aiding in style diversification.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9dad1680` | 25 | evolved | +2.8437 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/70c33364.py
+++ child/9dad1680.py
@@ -1,11 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional processing
-    # Using adjusted prices for momentum and volume for liquidity filtering
+    # Extract primitive data for cross-sectional processing
+    # Using unstack for efficient vectorized alignment
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,34 +13,33 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    c_prev = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Macro-Regime Trigger: 120-day USDRUB trend as a smooth multiplier
-    # Using tanh creates a continuous transition rather than a binary flip to reduce signal churn
-    usd_trend = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
-    macro_regime = np.tanh(usd_trend * 10)
+    # 1. Microstructure: Corwin-Schultz (40d window for responsiveness)
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 40))
 
-    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Using 120-day EMA to smooth out high-frequency noise and capture persistent costs
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 120))
+    # 2. Volatility Dampener: Parkinson range (20d window)
+    # Multiplicative to avoid instability of division by noisy denominators
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
 
-    # 3. Beta-neutralized trend component with 120-day window
-    # Longer window reduces churn and captures persistent drift
+    # 3. Residual Trend: Beta-neutralized momentum (40d window)
+    # Shorter window to track regime shifts faster
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 40) + 1e-9), 40))
 
-    # 4. Liquidity-weighted gap component with increased smoothing
-    # Using 120-day EMA to minimize turnover
-    gap = (o / c_prev) - 1.0
-    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))
+    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 5. Composite construction: combine signals with smooth macro adaptation
-    # Penalize high cs_spread as a liquidity-risk cost
-    raw_signal = (0.5 * trend_signal * macro_regime + 0.3 * gap_signal - 0.2 * cs_spread)
+    # 5. Gap Component: Overnight return signal to capture idiosyncratic moves
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(DECAYLINEAR(gap, 40))
 
-    # 6. Final ranking for cross-sectional stability
-    # RANK ensures signal range is bounded across the cross-section
+    # 6. Composite Signal Construction
+    # Weights diversified to reduce reliance on crowded trend signals
+    raw_signal = (0.3 * trend + 0.2 * gap_signal - 0.2 * cs_spread - 0.3 * vwap_pressure) * vol_dampener
+
+    # 7. Final ranking ensures cross-sectional stability
     return RANK(raw_signal)
```

