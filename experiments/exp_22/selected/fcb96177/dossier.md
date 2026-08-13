# Фактор `fcb96177` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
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
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 252-day window
    # Extended window to 252d to improve rank stability and reduce turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Liquidity Shock: Relative Amihud measure
    # Captures liquidity-risk premia; more stable than simple VWAP deviation
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))

    # 3. Continuous Trend Strength (replacing binary abs_mom)
    # Provides a smooth signal-to-noise ratio instead of a hard binary switch
    signal_to_noise = EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9)
    trend_strength = RANK(signal_to_noise)

    # 4. Volatility Scaling: Normalized Parkinson range
    # 252d window reduces sensitivity to short-term spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 5. Composite signal construction
    # Balanced weights to emphasize trend and liquidity, regularized by volatility
    raw_signal = (0.5 * trend + 0.3 * trend_strength - 0.2 * amihud_shock)
    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)

    # 6. Final cross-sectional ranking
    # Ensures uniform signal distribution and neutralizes outliers
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7914 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9607 | она же до штрафа за оборот |
| `rank_ic` | +0.0296 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5758 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2322 | RankICIR на окне допуска |
| `sharpe_val` | +0.6998 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9579 | Calmar там же |
| `mdd_val` | +0.2956 | максимальная просадка там же |
| `b2_sharpe` | +1.5533 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2605 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1321 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +67.7318 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9392 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9986 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d9f9c6ef`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `9e9d7c1d`

## Why this mutation
This mutation preserves the robust beta-neutral momentum framework while replacing rigid, high-churn microstructure components with more stable, volume-based liquidity measures. By extending lookback windows and softening binary filters, we aim to reduce signal turnover and improve Martin recency, addressing the primary performance bottlenecks identified in the lineage.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced hard binary momentum filter with a continuous signal-to-noise ratio.** — Binary switches cause abrupt rank changes and artificial drawdowns. Replacing them with a continuous weight improves signal stability and allows for smoother transitions between long and neutral states.
2. **Integrated an Amihud-based relative liquidity shock measure.** — Microstructure signals like VWAP deviation were too noisy. Using a rolling relative liquidity shock adds a distinct, lower-correlation mechanism that exploits liquidity risk premia.
3. **Extended EMA lookback windows for trend components from 126d to 252d.** — Shorter windows were overly sensitive to noise, causing high turnover (193.4) and poor rank autocorrelation (0.442). Longer windows increase stability and reduce turnover-related regularizer drag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fcb96177` | 27 | evolved | +2.7914 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d9f9c6ef` | 26 | evolved | +3.3273 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ff8096b7` | 24 | evolved | +3.2776 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d9f9c6ef.py
+++ child/fcb96177.py
@@ -4,42 +4,41 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional alignment
+    # Unstack data for cross-sectional processing
+    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
-    # Captured systemic market linkages via trend directionality
-    usd_trend = np.sign(usdrub.diff(60))
-    oil_trend = np.sign(brent.diff(60))
-    macro_factor = RANK(usd_trend + oil_trend)
+    # 1. Residual Trend: Beta-neutral momentum using 252-day window
+    # Extended window to 252d to improve rank stability and reduce turnover
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 2. Beta-neutralized trend component with 252-bar window
-    # Promotes rank stability and long-term trend persistence
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 2. Liquidity Shock: Relative Amihud measure
+    # Captures liquidity-risk premia; more stable than simple VWAP deviation
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))
 
-    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
-    # Captures rapidly changing microstructure conditions to reduce style correlation
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    # 3. Continuous Trend Strength (replacing binary abs_mom)
+    # Provides a smooth signal-to-noise ratio instead of a hard binary switch
+    signal_to_noise = EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9)
+    trend_strength = RANK(signal_to_noise)
 
-    # 4. Short-term Reversal: 5-day return flip
-    # Adds responsiveness to combat the 0.947 autocorrelation plateau
-    reversal_signal = RANK(-ret.rolling(5).sum())
+    # 4. Volatility Scaling: Normalized Parkinson range
+    # 252d window reduces sensitivity to short-term spikes
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
 
     # 5. Composite signal construction
-    # Balancing structural momentum, macro-filters, and new microstructure friction signals
-    # Weights optimized to prioritize diversity over pure trend following
-    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal
+    # Balanced weights to emphasize trend and liquidity, regularized by volatility
+    raw_signal = (0.5 * trend + 0.3 * trend_strength - 0.2 * amihud_shock)
+    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)
 
-    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
-    return RANK(raw_signal)+    # 6. Final cross-sectional ranking
+    # Ensures uniform signal distribution and neutralizes outliers
+    return RANK(final_signal)
```

