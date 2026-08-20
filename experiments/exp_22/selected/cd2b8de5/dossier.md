# Фактор `cd2b8de5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Continuous regime score based on 126d trend of log-returns
    # Smoother than SIGN, allowing for adaptive signal adjustment
    usd_log = np.log(usdrub)
    usd_regime = RANK(TS_MEAN(DELTA(usd_log, 1), 126))

    # 2. Daily Volatility: Parkinson range as a proxy for intraday range vol
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    
    # 3. Vol-of-Vol scaling: Suppress erratic assets to improve signal quality
    # Uses volatility of Parkinson vol to identify erratic price behavior
    vol_of_vol = TS_STD(park, 20)
    vol_dampener = 1.0 / (np.log1p(vol_of_vol) + 1.0)

    # 4. Residual Trend: 126-day beta-neutral momentum
    # Shortened from 252d to improve signal responsiveness
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)) * usd_regime

    # 5. Liquidity/Flow: Volume concentration
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 6. Gap Signal: Normalized overnight gap to capture informational lags
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap / (TS_STD(ret, 20) + 1e-9), 126))

    # 7. Final Composite: combine signals with vol-of-vol dampening
    # Weights adjusted to prioritize smoother residual trends
    raw_signal = (0.5 * trend + 0.3 * gap_signal + 0.2 * vol_conc) * vol_dampener

    # Rank to ensure cross-sectional stability and neutral distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4991 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7527 | она же до штрафа за оборот |
| `rank_ic` | +0.0175 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0166 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1756 | RankICIR на окне допуска |
| `sharpe_val` | +1.0700 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3164 | Calmar там же |
| `mdd_val` | +0.3134 | максимальная просадка там же |
| `b2_sharpe` | +2.5113 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4670 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0792 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.4365 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9006 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9697 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`573d82a3`; explore=`a6f8eff0`; inspirations=`b452be60`, `40f9c22a`

## Why this mutation
I introduced a volatility-of-volatility (vol-of-vol) scaling mechanism to filter out erratic stocks, and replaced the binary macro regime with a continuous regime-score to improve consistency. These changes address the high turnover and inconsistent performance (poor Martin_recency) identified in the program insights while maintaining the structural integrity of the residual trend strategy.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Added vol-of-vol scaling to suppress erratic assets; specifically used TS_STD(park, 20) as a dampener.** — Volatility-of-volatility is a robust indicator of market microstructure instability. This helps filter out tickers prone to sudden price swings, improving tail signal quality and risk-adjusted returns.
2. **Replaced binary USDRUB regime with a continuous, smoother relative regime score.** — Binary regime switching creates jagged transitions that increase turnover. A continuous score allows for a more gradual, adaptive response to macro shocks, which improves performance consistency across market regimes.
3. **Reduced trend lookback window from 252d to 126d.** — Excessive lookbacks lead to signal lag. Shortening the window improves the information diffusion horizon and responsiveness to recent structural trends, addressing the rigid parameter tuning insight.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd2b8de5` | 35 | evolved | +1.4991 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `573d82a3` | 28 | evolved | +2.4901 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf0e3658` | 26 | evolved | +2.5296 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e9350316` | 24 | evolved | +3.9594 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e1d7e2b5` | 23 | evolved | +3.6444 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/573d82a3.py
+++ child/cd2b8de5.py
@@ -1,47 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using unstack to convert (begin, secid) to (begin, secid) wide format
+    # Unpack market data
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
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
+    # 1. Macro-Regime: Continuous regime score based on 126d trend of log-returns
+    # Smoother than SIGN, allowing for adaptive signal adjustment
+    usd_log = np.log(usdrub)
+    usd_regime = RANK(TS_MEAN(DELTA(usd_log, 1), 126))
+
+    # 2. Daily Volatility: Parkinson range as a proxy for intraday range vol
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    
+    # 3. Vol-of-Vol scaling: Suppress erratic assets to improve signal quality
+    # Uses volatility of Parkinson vol to identify erratic price behavior
+    vol_of_vol = TS_STD(park, 20)
+    vol_dampener = 1.0 / (np.log1p(vol_of_vol) + 1.0)
+
+    # 4. Residual Trend: 126-day beta-neutral momentum
+    # Shortened from 252d to improve signal responsiveness
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)) * usd_regime
 
-    # 2. Information Diffusion: Intraday vs Overnight gap
-    # Captures overnight news sentiment vs intraday reversal tendency
-    gap = (o / c.shift(1)) - 1.0
-    intraday = (c / o) - 1.0
-    gap_signal = RANK(gap - intraday)
+    # 5. Liquidity/Flow: Volume concentration
+    vol_conc = RANK(v / TS_MEAN(v, 20))
 
-    # 3. Liquidity Shock: Relative Amihud measure
-    # Captures liquidity-risk premia; more stable than simple VWAP deviation
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))
+    # 6. Gap Signal: Normalized overnight gap to capture informational lags
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    gap_signal = RANK(DECAYLINEAR(gap / (TS_STD(ret, 20) + 1e-9), 126))
 
-    # 4. Volatility Scaling: Normalized Parkinson range
-    # 252d window reduces sensitivity to short-term spikes
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
+    # 7. Final Composite: combine signals with vol-of-vol dampening
+    # Weights adjusted to prioritize smoother residual trends
+    raw_signal = (0.5 * trend + 0.3 * gap_signal + 0.2 * vol_conc) * vol_dampener
 
-    # 5. Composite signal construction
-    # Balanced weights to emphasize trend and gap-diffusion, regularized by volatility
-    # Gap component added to differentiate from saturated drift/momentum models
-    raw_signal = (0.4 * trend + 0.3 * gap_signal - 0.3 * amihud_shock)
-    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)
-
-    # 6. Final cross-sectional ranking
-    # Ensures uniform signal distribution and neutralizes outliers
-    return RANK(final_signal)+    # Rank to ensure cross-sectional stability and neutral distribution
+    return RANK(raw_signal)
```

