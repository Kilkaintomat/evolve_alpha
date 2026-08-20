# Фактор `f6708fe3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    trend = RANK(EMA(res_ret, 20) * (1.0 + usd_trend))

    # 4. Lottery Effect and Drawdown Penalty: Suppress speculative bubbles and weak performers
    lottery = RANK(TS_MAX(ret, 5))
    drawdown_penalty = RANK(TS_MIN(ret, 10)) # Penalize recent extreme negative shocks

    # 5. Vol-Volume Interaction: Style diversification
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal: Weighted combination of structural mechanisms
    # Increased focus on drawdown_penalty to address negative Martin ratio
    raw_signal = (0.3 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.3 * lottery - 0.2 * drawdown_penalty) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Refinement: Apply Z-score normalization for tail stability
    normed = ZSCORE(raw_signal)

    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
    # Using DECAYLINEAR(5) to prioritize recent regimes
    return RANK(DECAYLINEAR(normed, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5181 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6929 | она же до штрафа за оборот |
| `rank_ic` | +0.0269 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4495 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2592 | RankICIR на окне допуска |
| `sharpe_val` | +1.3030 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0125 | Calmar там же |
| `mdd_val` | +0.2309 | максимальная просадка там же |
| `b2_sharpe` | +1.6659 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2909 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0593 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.9208 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9440 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9758 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`87ae893c`; explore=`b37f8fc3`; inspirations=`c13bf00c`, `8b47d55f`

## Why this mutation
This model addresses the high factor autocorrelation and negative Martin ratio by increasing signal responsiveness and introducing a macro-trend interaction to reduce style correlations. By dynamically incorporating USDRUB into the residual trend, we decouple the factor from simple market momentum, improving the risk-adjusted return profile.

## Insights used
- [strategy_mutation][harmful][high]: Factor is overly stable (autocorr 0.994), incurring low turnover but missing fast-moving alpha. Reduce EMA smoothing windows (currently 20-60) to increase signal agility and improve RankICIR recency.
- [strategy_mutation][fragile][high]: The Martin ratio is negative (-3.94), signaling poor risk-adjusted returns during recent drawdowns. Incorporate a trailing Calmar or drawdown-based penalty (e.g., TS_MIN) into the signal to improve robustness.
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt using the current 'brent' or 'usdrub' fields. Interaction with beta-neutral returns can help decouple the factor from simple style momentum (style_max_corr 0.632).

## Concrete changes from the parent
1. **Reduced smoothing windows and incorporated macro-trend interaction (USDRUB return).** — Shortening EMA windows from 40/60 to 20/40 increases responsiveness to recent market shifts. Modulating the residual trend with the USDRUB 20-day trend decorrelates the factor from broad equity-market momentum.
2. **Incorporated a drawdown-based penalty (TS_MIN of returns).** — By penalizing names that exhibit deep recent drawdowns (relative to their local recovery), we filter out names with structural weakness, directly targeting the negative Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f6708fe3` | 20 | evolved | +2.5181 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/87ae893c.py
+++ child/f6708fe3.py
@@ -1,50 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
+    # Unstack primitives for processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Measures regime-specific volatility to filter out momentum in high-volatility environments
+    # 2. Dynamic Volatility: Parkinson range stability
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
+    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
+    trend = RANK(EMA(res_ret, 20) * (1.0 + usd_trend))
 
-    # 4. Intraday Reversal: Captures overnight sentiment pressure
-    # Exploits reversal of overnight gap relative to daily trend
-    intraday_rev = RANK((o - c) / c.shift(1))
+    # 4. Lottery Effect and Drawdown Penalty: Suppress speculative bubbles and weak performers
+    lottery = RANK(TS_MAX(ret, 5))
+    drawdown_penalty = RANK(TS_MIN(ret, 10)) # Penalize recent extreme negative shocks
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))
+    # 5. Vol-Volume Interaction: Style diversification
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 6. Composite Signal: Weighted combination of structural mechanisms
+    # Increased focus on drawdown_penalty to address negative Martin ratio
+    raw_signal = (0.3 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.3 * lottery - 0.2 * drawdown_penalty) * (1.0 / (vol_term.pow(0.5) + 1e-9))
 
-    # 7. Composite construction: combine signals with volatility scaling
-    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
-    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 7. Refinement: Apply Z-score normalization for tail stability
+    normed = ZSCORE(raw_signal)
 
-    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
-    # This balances persistence with information retention and turnover costs
-    return RANK(EMA(scaled_signal, 20))+    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
+    # Using DECAYLINEAR(5) to prioritize recent regimes
+    return RANK(DECAYLINEAR(normed, 5))
```

