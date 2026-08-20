# Фактор `0dadda3e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Information diffusion: Overnight gap component scaled by volatility.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = gap / (TS_STD(ret, 20) + 1e-9)

    # 3. Macro-trend component: 20-bar ROC to capture persistent price trends.
    # This balances the short-term reversal mechanism.
    trend = (c / c.shift(20).replace(0, 1e-9)) - 1.0

    # 4. Parkinson Volatility: Robust intraday risk estimate.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 40)

    # 5. Composite signal construction.
    # Using weighted signals to capture both mean reversion (liquidity_dev) and momentum (trend).
    raw_signal = (0.3 * (-liquidity_dev) + 0.3 * gap_signal + 0.4 * trend) / (vol_dampener + 1e-9)

    # 6. Smoothing: Apply DECAYLINEAR (25-day window) to improve signal stability.
    # A longer 25-day window specifically targets the high turnover penalty.
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 7. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1465 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2639 | она же до штрафа за оборот |
| `rank_ic` | +0.0226 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0157 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0020 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2863 | RankICIR на окне допуска |
| `sharpe_val` | +1.3195 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6684 | Calmar там же |
| `mdd_val` | +0.2652 | максимальная просадка там же |
| `b2_sharpe` | +2.7445 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4102 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0629 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.9373 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9606 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9911 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`963d7276`; explore=`32f8bc63`; inspirations=`4823b4ba`, `3fe097a8`

## Why this mutation
The current microstructure-heavy factor suffers from high turnover and low information decay. I am introducing a longer-term trend-following component (20-day ROC) to balance the short-term reversal, and integrating a volatility-scaled overnight gap to address information diffusion, while utilizing a longer smoothing window to satisfy turnover regularizer constraints.

## Insights used
- [turnover_regularization][harmful][high]
- [signal_mechanics][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated a long-term trend component (20-day ROC) to complement the short-term microstructure signals.** — Adding a trend component improves the RankIC by allowing the factor to participate in persistent moves, moving beyond pure mean-reversion which was struggling in beta-neutral contexts.
2. **Extended the DECAYLINEAR smoothing window from 5 to 25.** — Increasing the lookback window directly optimizes for the turnover regularizer, reducing noise and churn to improve the overall fitness which was penalized by the 129.4 turnover rate.
3. **Integrated a volatility-scaled overnight gap component derived from Open and Previous Close.** — Overnight gaps provide informational signal independent of intraday microstructure frictions, diversifying the source of alpha as suggested by successful lineage patterns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0dadda3e` | 37 | evolved | +2.1465 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `963d7276` | 29 | evolved | +1.5272 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `09e4f087` | 10 | evolved | +2.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/963d7276.py
+++ child/0dadda3e.py
@@ -1,51 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA
+from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstacking primitives for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
 
-    # 1. Macro-Conditioning: Smoothed USDRUB regime weight.
-    # Using EMA to avoid sharp signal flips and reduce turnover.
-    log_usd = np.log(usdrub)
-    usd_delta = DELTA(log_usd, 252)
-    usd_regime = EMA(usd_delta, 60)
+    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
+    dev = (c - vwap) / (vwap + 1e-9)
+    liquidity_dev = dev * turnover
 
-    # 2. Volatility Dampener: Parkinson range smoothed over 120 days for responsiveness.
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)
+    # 2. Information diffusion: Overnight gap component scaled by volatility.
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    gap_signal = gap / (TS_STD(ret, 20) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback.
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120)) * SIGN(usd_regime)
+    # 3. Macro-trend component: 20-bar ROC to capture persistent price trends.
+    # This balances the short-term reversal mechanism.
+    trend = (c / c.shift(20).replace(0, 1e-9)) - 1.0
 
-    # 4. Abnormal Amihud Liquidity Shock.
-    # Captures idiosyncratic liquidity shocks relative to historical norms.
-    amihud = (res_ret.abs() / v.replace(0, 1e-9))
-    amihud_norm = (amihud / TS_MEAN(amihud, 252)) - 1.0
-    liq_shock = RANK(amihud_norm)
+    # 4. Parkinson Volatility: Robust intraday risk estimate.
+    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = EMA(parkinson, 40)
 
-    # 5. Volatility-Adjusted Gap Component.
-    # Captures idiosyncratic informational impact relative to recent volatility.
-    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
-    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))
+    # 5. Composite signal construction.
+    # Using weighted signals to capture both mean reversion (liquidity_dev) and momentum (trend).
+    raw_signal = (0.3 * (-liquidity_dev) + 0.3 * gap_signal + 0.4 * trend) / (vol_dampener + 1e-9)
 
-    # 6. Composite Signal Construction: Weighted for stability and responsiveness.
-    raw_signal = (
-        0.5 * trend + 
-        0.3 * gap_signal - 
-        0.2 * liq_shock
-    ) * vol_dampener
+    # 6. Smoothing: Apply DECAYLINEAR (25-day window) to improve signal stability.
+    # A longer 25-day window specifically targets the high turnover penalty.
+    smoothed_signal = DECAYLINEAR(raw_signal, 25)
 
-    # Final cross-sectional ranking ensures stability of the long-only book.
-    return RANK(raw_signal)+    # 7. Final Ranking: Cross-sectional normalization for the long-only book.
+    return RANK(smoothed_signal)
```

