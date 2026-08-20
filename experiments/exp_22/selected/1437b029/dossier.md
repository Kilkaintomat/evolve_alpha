# Фактор `1437b029` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous USDRUB trend strength to avoid binary regime flips
    # Smoothed over 60 days to provide stable, low-churn macro tilt
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = EMA(usd_delta, 60)

    # 2. Volatility Control: 63-day Parkinson volatility to scale exposure
    # Inverting the rank to prioritize lower-volatility regime stabilization
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1e-9)

    # 3. Microstructure: Normalized Amihud liquidity shock
    # Captures liquidity demand pressure rather than pure momentum
    amihud = (ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK((amihud / TS_MEAN(amihud.fillna(method='ffill'), 63)) - 1.0)

    # 4. Information Diffusion: Overnight vs Intraday Gap
    # Exploits the tendency for information to be discovered overnight, decorrelating from daily trends
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))

    # 5. Composite Alpha Construction
    # Combine macro, liquidity, and gap signals with volatility-based scaling
    # Weights are balanced to prioritize non-momentum alpha sources
    raw_signal = (
        0.4 * SIGN(usd_regime) * RANK(ret) + 
        0.3 * gap_signal - 
        0.3 * liq_shock
    ) * vol_dampener

    # 6. Smoothing: Increase decay window to 20 to reduce turnover and align with market information horizon
    # This stabilizes the ranking and targets a lower annual turnover
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2764 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3689 | она же до штрафа за оборот |
| `rank_ic` | +0.0137 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4961 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1269 | RankICIR на окне допуска |
| `sharpe_val` | +0.2764 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4982 | Calmar там же |
| `mdd_val` | +0.3706 | максимальная просадка там же |
| `b2_sharpe` | +0.4299 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0689 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0588 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.0053 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9798 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fcb96177`; explore=`9ac4fd89`; inspirations=`b452be60`, `963d7276`

## Why this mutation
I am shifting the mechanism from momentum-heavy residual returns to a microstructure-focused alpha that exploits overnight/intraday information diffusion and Amihud-based liquidity divergence. By replacing the brittle binary macro-regime trigger with a continuous USDRUB trend-strength scaling and doubling down on short-term gap signals, I aim to lower style correlation and reduce reliance on saturated momentum signals.

## Insights used
- strategy_mutation
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replaced the binary USDRUB regime trigger with a continuous USDRUB trend-strength scaler.** — Binary regimes create sharp, disruptive rank shifts that increase turnover and reduce performance stability; continuous scaling allows for smoother, more nuanced adaptation to macro environments.
2. **Introduced an overnight/intraday gap signal mechanism to capture information diffusion.** — Overnight price gaps are structurally distinct from daily momentum and provide an orthogonal source of alpha, addressing the 'momentum clone' issue identified in the lineage.
3. **Increased the smoothing horizon for final signal construction using a longer DECAYLINEAR window.** — High signal turnover was a major performance drag; increasing the decay window stabilizes the factor ranking and reduces the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1437b029` | 32 | evolved | +1.2764 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fcb96177` | 27 | evolved | +2.7914 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d9f9c6ef` | 26 | evolved | +3.3273 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ff8096b7` | 24 | evolved | +3.2776 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcb96177.py
+++ child/1437b029.py
@@ -1,44 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Residual Trend: Beta-neutral momentum using 252-day window
-    # Extended window to 252d to improve rank stability and reduce turnover
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 1. Macro-Conditioning: Continuous USDRUB trend strength to avoid binary regime flips
+    # Smoothed over 60 days to provide stable, low-churn macro tilt
+    usd_delta = DELTA(np.log(usdrub), 60)
+    usd_regime = EMA(usd_delta, 60)
 
-    # 2. Liquidity Shock: Relative Amihud measure
-    # Captures liquidity-risk premia; more stable than simple VWAP deviation
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))
+    # 2. Volatility Control: 63-day Parkinson volatility to scale exposure
+    # Inverting the rank to prioritize lower-volatility regime stabilization
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1e-9)
 
-    # 3. Continuous Trend Strength (replacing binary abs_mom)
-    # Provides a smooth signal-to-noise ratio instead of a hard binary switch
-    signal_to_noise = EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9)
-    trend_strength = RANK(signal_to_noise)
+    # 3. Microstructure: Normalized Amihud liquidity shock
+    # Captures liquidity demand pressure rather than pure momentum
+    amihud = (ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    liq_shock = RANK((amihud / TS_MEAN(amihud.fillna(method='ffill'), 63)) - 1.0)
 
-    # 4. Volatility Scaling: Normalized Parkinson range
-    # 252d window reduces sensitivity to short-term spikes
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
+    # 4. Information Diffusion: Overnight vs Intraday Gap
+    # Exploits the tendency for information to be discovered overnight, decorrelating from daily trends
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))
 
-    # 5. Composite signal construction
-    # Balanced weights to emphasize trend and liquidity, regularized by volatility
-    raw_signal = (0.5 * trend + 0.3 * trend_strength - 0.2 * amihud_shock)
-    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)
+    # 5. Composite Alpha Construction
+    # Combine macro, liquidity, and gap signals with volatility-based scaling
+    # Weights are balanced to prioritize non-momentum alpha sources
+    raw_signal = (
+        0.4 * SIGN(usd_regime) * RANK(ret) + 
+        0.3 * gap_signal - 
+        0.3 * liq_shock
+    ) * vol_dampener
 
-    # 6. Final cross-sectional ranking
-    # Ensures uniform signal distribution and neutralizes outliers
-    return RANK(final_signal)+    # 6. Smoothing: Increase decay window to 20 to reduce turnover and align with market information horizon
+    # This stabilizes the ranking and targets a lower annual turnover
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

