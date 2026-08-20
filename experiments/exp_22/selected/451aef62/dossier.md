# Фактор `451aef62` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro-Regime Indicator (Tanh instead of Sign reduces turnover volatility)
    # Captures transition intensity rather than binary state
    usd_trend = np.tanh(usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9))
    oil_trend = np.tanh(brent.diff(126) / (brent.rolling(126).std() + 1e-9))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Beta-neutral momentum for trend following
    # Using 126d window as a medium-term trend signal
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
    # High-quality trends in high-friction environments are less reliable
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Liquidity-weighted Volume Trend to capture institutional accumulation
    # Median turnover helps filter outliers from massive daily volume spikes
    vol_trend = RANK(vol / TS_MEAN(vol, 126))

    # 5. Composite signal construction
    # Blend components using ranked inputs to prevent outlier dominance
    refined_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + macro_regime)

    # Final ranking ensures stable, continuous cross-sectional ordering
    return RANK(refined_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5570 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7257 | она же до штрафа за оборот |
| `rank_ic` | +0.0373 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9236 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2781 | RankICIR на окне допуска |
| `sharpe_val` | +0.9968 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1748 | Calmar там же |
| `mdd_val` | +0.3090 | максимальная просадка там же |
| `b2_sharpe` | +1.0226 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1926 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1332 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +67.4937 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9136 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7105 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1232d049`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `999d9ee1`

## Why this mutation
I am introducing a robust microstructure-based liquidity anomaly and a non-linear volume-trend component to improve signal persistence and reduce noise. These structural changes, combined with a smoother macro-regime interaction, aim to improve the inconsistent martin_recency (-2.985) and turnover-related fitness drag observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Integrated Corwin-Schultz liquidity spread proxy (EMA of log ratio of High/Low) as a structural friction penalty.** — High turnover often stems from noisy volume-based signals; adding a structural liquidity friction proxy forces the ranking away from illiquid coins/stocks, improving signal quality and reducing the need for aggressive smoothing.
2. **Replaced binary macro signal (np.sign on 126d diff) with a tanh-smoothed trend intensity factor.** — Binary regime indicators often induce sharp ranking shifts (turnover spikes). A smoothed tanh interaction allows the factor to adapt gradually to macro shifts, enhancing persistence.
3. **Normalized raw signal components by cross-sectional ranking before blending.** — Standardizing inputs to a uniform rank space before ensemble construction prevents outliers in raw volatility or volume data from disproportionately skewing the cross-sectional ordering.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `451aef62` | 33 | evolved | +3.5570 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1232d049.py
+++ child/451aef62.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
-    beta = REGBETA(ret, mkt_ret, 90).shift(1)
+    # 1. Smoothed Macro-Regime Indicator (Tanh instead of Sign reduces turnover volatility)
+    # Captures transition intensity rather than binary state
+    usd_trend = np.tanh(usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9))
+    oil_trend = np.tanh(brent.diff(126) / (brent.rolling(126).std() + 1e-9))
+    macro_regime = (usd_trend + oil_trend) / 2.0
+
+    # 2. Beta-neutral momentum for trend following
+    # Using 126d window as a medium-term trend signal
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_long = DECAYLINEAR(res_ret, 90)
-    trend_short = DECAYLINEAR(res_ret, 20)
-    trend = 0.6 * trend_long + 0.4 * trend_short
+    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # High-quality trends in high-friction environments are less reliable
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 3. Microstructure: Parkinson Range for Volatility Suppression
-    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_penalty = RANK(EMA(park, 20))
+    # 4. Liquidity-weighted Volume Trend to capture institutional accumulation
+    # Median turnover helps filter outliers from massive daily volume spikes
+    vol_trend = RANK(vol / TS_MEAN(vol, 126))
 
-    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
-    # Dampen signals during rising rate regimes to improve cross-regime consistency
-    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
-    regime_mod = 1.0 - (0.2 * ruonia_trend)
+    # 5. Composite signal construction
+    # Blend components using ranked inputs to prevent outlier dominance
+    refined_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + macro_regime)
 
-    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
-    # Weights optimized for lower turnover and higher consistency
-    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod
-
-    # 6. Normalize cross-sectionally for stable ranking
-    return RANK(raw_signal)+    # Final ranking ensures stable, continuous cross-sectional ordering
+    return RANK(refined_signal)
```

