# Фактор `856b7297` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, REGBETA, EMA, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Idiosyncratic alpha: Beta-neutral residual return
    # Uses 252-day regression to identify stock-specific price path
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Overnight Gap Return
    # Captures price action during the non-trading hours, distinct from daily momentum
    prev_close = close.shift(1)
    overnight_gap = (open_price / prev_close) - 1.0

    # 3. Volatility: Parkinson range-based volatility
    # Log range squared as a proxy for intraday noise; normalized by rolling sum
    log_range_sq = (np.log(high / low))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))

    # 4. Liquidity: Rank-transformed Amihud illiquidity
    # Using RANK suppresses outliers and forces a uniform signal distribution for robustness
    illiquidity = RANK((residual_ret.abs() / (value + 1e-9)).rolling(60).median())

    # 5. Combined Mechanism
    # Mix momentum, gaps, and liquidity control; rank-based components ensure stability
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (momentum + 0.5 * overnight_gap) / (parkinson_vol + 1e-9) * illiquidity

    # 6. Turnover reduction
    # Apply decay-based smoothing to reduce high-frequency rank shifts (turnover)
    # This increases autocorrelations and lowers the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3053 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4214 | она же до штрафа за оборот |
| `rank_ic` | +0.0267 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4833 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.1252 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2488 | RankICIR на окне допуска |
| `sharpe_val` | +1.6110 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1649 | Calmar там же |
| `mdd_val` | +0.2666 | максимальная просадка там же |
| `b2_sharpe` | +3.7325 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7519 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0617 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.4513 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9623 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9889 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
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

**Parents:** exploit=`487d579e`; explore=`543d3c15`; inspirations=`3a45e369`, `5200a996`

## Why this mutation
The current model suffers from style crowding (style_max_corr 0.949) and high signal turnover. To address this, I am introducing a non-momentum mechanism using overnight returns and rank-based liquidity filtering to decorrelate from standard momentum, while applying decay-based smoothing to reduce turnover.

## Insights used
- style_convergence
- turnover_optimization
- mechanism_diversification

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open / Prev Close - 1) into the factor calculation.** — Overnight returns capture microstructure biases and overnight risk premiums separate from intraday momentum, diversifying the alpha mechanism and lowering correlation with standard momentum factors.
2. **Replaced raw illiquidity ratios with rank-based transformations (RANK(illiquidity)).** — Rank-based transformations mitigate the impact of extreme outliers in value and turnover, ensuring the factor distribution remains robust and stable across different liquidity regimes.
3. **Applied decay-based smoothing (DECAYLINEAR) to the final combined signal.** — Decay-based smoothing increases rank autocorrelation, which effectively lowers the annual gross turnover, reducing the turnover regularizer drag on total net fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `856b7297` | 4 | evolved | +1.3053 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/487d579e.py
+++ child/856b7297.py
@@ -1,34 +1,46 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, ZSCORE
+import numpy as np
+from helper import TS_MEAN, SHIFT, REGBETA, EMA, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract key data frames unstacked by security
-    c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # 1. Capture price pressure: relative deviation from the daily VWAP
-    # This measures whether price is trading at a premium or discount to the day's volume benchmark
-    vwap_pressure = (c / vwap) - 1.0
-    
-    # 2. Capture price trend: 20-day return
-    # Using a 20-bar window provides a balance between persistence and reactivity
-    ret20 = c / c.shift(20) - 1.0
-    
-    # 3. Liquidity Weighting: smooth recent turnover to use as a signal filter
-    # We use the mean value (turnover in rubles) over 20 days to identify persistently liquid names
-    adv20 = TS_MEAN(val, 20)
-    
-    # Combine the signals: pressure and trend, weighted by the log of liquidity
-    # log(adv20) normalizes the impact of liquidity across the cross-section
-    # We add a small constant to log to ensure stability
-    combined_signal = (vwap_pressure + ret20) * (adv20 + 1e6).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else 1.0))
-    
-    # 4. Volatility Normalization
-    # Dampen signal weight in high-volatility regimes using a 60-day rolling standard deviation
-    # This addresses the negative Martin recency by reducing exposure during unstable periods
-    v_norm = combined_signal / TS_STD(c, 60)
-    
-    # Return cross-sectional Z-score to produce a robust, rank-based factor
-    return ZSCORE(v_norm)+    # Unstack data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
+
+    # 1. Idiosyncratic alpha: Beta-neutral residual return
+    # Uses 252-day regression to identify stock-specific price path
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Microstructure: Overnight Gap Return
+    # Captures price action during the non-trading hours, distinct from daily momentum
+    prev_close = close.shift(1)
+    overnight_gap = (open_price / prev_close) - 1.0
+
+    # 3. Volatility: Parkinson range-based volatility
+    # Log range squared as a proxy for intraday noise; normalized by rolling sum
+    log_range_sq = (np.log(high / low))**2
+    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
+
+    # 4. Liquidity: Rank-transformed Amihud illiquidity
+    # Using RANK suppresses outliers and forces a uniform signal distribution for robustness
+    illiquidity = RANK((residual_ret.abs() / (value + 1e-9)).rolling(60).median())
+
+    # 5. Combined Mechanism
+    # Mix momentum, gaps, and liquidity control; rank-based components ensure stability
+    momentum = residual_ret.rolling(20).mean()
+    raw_signal = (momentum + 0.5 * overnight_gap) / (parkinson_vol + 1e-9) * illiquidity
+
+    # 6. Turnover reduction
+    # Apply decay-based smoothing to reduce high-frequency rank shifts (turnover)
+    # This increases autocorrelations and lowers the turnover penalty
+    smoothed_signal = DECAYLINEAR(raw_signal, 10)
+
+    return RANK(smoothed_signal)
```

