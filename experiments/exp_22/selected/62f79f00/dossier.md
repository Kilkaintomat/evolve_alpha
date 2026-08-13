# Фактор `62f79f00` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into cross-sectional format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Extended windows to better align with beta estimation periods
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Use EMA to capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Differentiates from momentum by penalizing names with high impact
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Lottery-Effect Penalty: Expanded window to 60 days for sustained regime detection
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 6. Composite construction: combine signals with volatility scaling
    # Weights adjusted to reduce reliance on simple gap signals
    raw_signal = (0.5 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Increased EMA window to improve turnover and autocorrelation
    # EMA(40) balances persistence with information retention
    return RANK(EMA(scaled_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9295 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9587 | она же до штрафа за оборот |
| `rank_ic` | +0.0396 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0559 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3514 | RankICIR на окне допуска |
| `sharpe_val` | +1.0588 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3827 | Calmar там же |
| `mdd_val` | +0.2566 | максимальная просадка там же |
| `b2_sharpe` | +2.5149 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4645 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1329 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.6702 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9981 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b347467f`; explore=`407b1085`; inspirations=`2d829e38`, `25ed0dec`

## Why this mutation
Increased signal churn is addressed by replacing the short DECAYLINEAR(7) with a more stable, longer-windowed composite, and style correlation is reduced by introducing an Amihud liquidity-divergence term. These changes aim to lower signal turnover while maintaining the high-quality alpha signal detected in the residual trend mechanics.

## Insights used
- strategy_mutation: The factor suffers from high factor_autocorr_raw (0.977) and style_max_corr (0.839), indicating it is a slow-moving clone of momentum/volatility factors. The mechanism relies too heavily on static weights.
- turnover_regularization: High signal turnover (40.7) relative to the 0.977 autocorrelation indicates the smoothing DECAYLINEAR(7) is insufficient. The turnover regularizer penalty (0.102) significantly drags down the primary fitness.
- mechanism_expansion: Current microstructure signals (CS spread, relative volume) are static. Introduce a dynamic Amihud liquidity measure or a price-volume divergence term to differentiate from existing momentum style anchors.

## Concrete changes from the parent
1. **Replaced the volatile DECAYLINEAR(7) smoothing with a longer-window EMA(40) and applied rank-based stability constraints.** — High turnover metrics indicated the previous smoothing was overly reactive to noise; a longer window dampens churn and improves the stability of the long-only book, reducing turnover costs.
2. **Incorporated an Amihud liquidity-divergence term directly into the alpha composite.** — By replacing static microstructure signals with a dynamic measure of liquidity friction relative to price movement, we differentiate the factor from canonical momentum anchors and improve style_max_corr.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `62f79f00` | 17 | evolved | +3.9295 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b347467f.py
+++ child/62f79f00.py
@@ -1,44 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Extract raw data into cross-sectional format
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Momentum: 60-day price change
-    # Captured as rank-based to make it robust to cross-sectional outliers
-    mom = RANK(adj_c - SHIFT(adj_c, 60))
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Overnight Gap with Regime Conditioning
-    # Aligning gaps with market regime filter improves signal persistence
-    gap = (o / SHIFT(c, 1)) - 1.0
-    gap_persistence = TS_CORR(gap, mkt, 20)
-    gap_signal = RANK(gap * gap_persistence)
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    # Extended windows to better align with beta estimation periods
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Microstructure: Normalized Parkinson volatility
-    # Captures intraday range-based vol, used as a contrarian signal
-    parkinson_vol = RANK(np.log(h / l)**2)
+    # 3. Residual Trend Component: Use EMA to capture persistent drift
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Amihud Liquidity measure to penalize illiquid/noisy names
-    # Reduces sensitivity to high-impact transaction noise, lowering turnover
-    amihud = RANK(ret.abs() / val)
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    # Differentiates from momentum by penalizing names with high impact
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
-    # Macro-trend from USDRUB trends adds FX-regime sensitivity
-    macro_trend = RANK(SLOPE_T(usdrub, 22))
-    raw_signal = (mom + gap_signal - parkinson_vol) * macro_trend
+    # 5. Lottery-Effect Penalty: Expanded window to 60 days for sustained regime detection
+    lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 6. Smoothing: Increase EMA window to 20 to reduce turnover churn
-    # Liquidity filter applied here to dampen signals in illiquid names
-    smoothed = EMA(raw_signal, 20)
-    return smoothed * (1.0 - amihud)+    # 6. Composite construction: combine signals with volatility scaling
+    # Weights adjusted to reduce reliance on simple gap signals
+    raw_signal = (0.5 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 7. Smoothing: Increased EMA window to improve turnover and autocorrelation
+    # EMA(40) balances persistence with information retention
+    return RANK(EMA(scaled_signal, 40))
```

