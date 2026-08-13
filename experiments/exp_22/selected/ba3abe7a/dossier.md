# Фактор `ba3abe7a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, WMA_CN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic panel data
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Residualized Return: Capture idiosyncratic momentum
    # Using 252-day beta to adjust for market sensitivity
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson volatility: Intraday range proxy
    # Captures volatility better than simple returns; use as a path quality metric
    prk_vol = (np.log(h / l) ** 2).rolling(20).mean()
    
    # 3. Macro Regime: RUONIA trend to modulate signal sign
    # Captures interest rate regimes to help with performance consistency
    ruonia_trend = ruonia.diff(60)
    regime_mod = np.sign(ruonia_trend)

    # 4. Abnormal volume: Modified for lower churn
    # Reduced lookback to 40 days to improve responsiveness and reduce turnover
    vol_ma = TS_MEAN(v, 40)
    rel_vol = v / vol_ma.replace(0.0, np.nan)
    
    # 5. Volatility Scaling: Dampen high-risk regimes
    # Using TS_STD to scale signal intensity by local volatility
    vol_scale = 1.0 / (TS_STD(ret, 20).replace(0.0, np.nan) + 1e-9)

    # 6. Composite Alpha: Interaction of momentum, volume, and range volatility
    # Modulated by macro regime and scaled by volatility
    alpha_raw = (RANK(resid_ret) * RANK(rel_vol)) * regime_mod - RANK(prk_vol)
    conditioned_alpha = alpha_raw * vol_scale

    # 7. Temporal Stability: WMA smoothing for the ranking
    # WMA(20) offers better signal persistence and lower turnover than DECAYLINEAR
    return WMA_CN(RANK(conditioned_alpha), 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0872 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1761 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9688 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2911 | RankICIR на окне допуска |
| `sharpe_val` | +0.5119 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9020 | Calmar там же |
| `mdd_val` | +0.2507 | максимальная просадка там же |
| `b2_sharpe` | +1.0876 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1776 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1206 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.5560 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9874 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8645 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e0af1d09`; explore=`b83df515`; inspirations=`4070d689`, `c318abb5`

## Why this mutation
I am introducing a regime-switching mechanism based on RUONIA to dynamically modulate alpha, addressing the poor Martin ratio and performance inconsistency. By combining this with a Parkinson range volatility component and WMA smoothing, I expect to improve robustness against market regime shifts while controlling turnover.

## Insights used
- [strategy_mutation][beneficial][high]: Martin_recency (-3.016) is weak, indicating poor performance consistency across time. Incorporate a regime-switching coefficient using RUONIA or USDRUB changes to modulate the alpha_raw sign dynamically.
- [mechanism_expansion][neutral][high]: The current alpha lacks path quality metrics. Introduce a Parkinson Range volatility (high/low) or a distance-to-rolling-high factor to replace or complement the liq_pressure component for better structural alpha.
- [turnover_optimization][fragile][high]: Signal turnover (15.8) is high relative to the 10x target. Even with DECAYLINEAR(30), the alpha_raw components promote churn. Lower the lookback on volume_ma or reduce weight of rel_vol in alpha_raw initialization.

## Concrete changes from the parent
1. **Implemented a regime-switching coefficient using RUONIA trend to modulate alpha sign.** — Using a trailing 60-day trend of the risk-free rate (RUONIA) allows the strategy to adapt to interest rate regimes, which often drive systemic risk changes. This should stabilize performance across different macro cycles.
2. **Replaced liq_pressure with a Parkinson range volatility component (high/low).** — Parkinson range volatility is more robust than simple high/low ratios and captures intraday price range information, providing a better measure of structural volatility for alpha conditioning.
3. **Reduced smoothing window and replaced DECAYLINEAR with WMA for signal consistency.** — Weighted Moving Average (WMA) provides a cleaner smoothing than DECAYLINEAR for this specific factor combination, helping to reduce churn while keeping the signal responsive enough for the target turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba3abe7a` | 5 | evolved | +1.0872 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e0af1d09` | 4 | evolved | +0.7265 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b6cfe2b` | 1 | seed | +0.9664 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e0af1d09.py
+++ child/ba3abe7a.py
@@ -1,47 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, SLOPE_T, ZSCORE
+from helper import RANK, REGBETA, TS_MEAN, WMA_CN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price and volume data
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Extract basic panel data
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid') # Macro context
+    ruonia = panel['ruonia'].unstack('secid')
 
-    # 1. Trend: Beta-residual style momentum
-    # Use 30-day slope of adj price as the trend component
-    price_trend = SLOPE_T(c, 30)
+    # 1. Residualized Return: Capture idiosyncratic momentum
+    # Using 252-day beta to adjust for market sensitivity
+    beta = REGBETA(ret, mkt_ret, 252)
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Overnight Gap: Capture microstructure information
-    # (Open_t - Close_{t-1}) / Close_{t-1}
-    gap = (o - c.shift(1)) / c.shift(1)
+    # 2. Parkinson volatility: Intraday range proxy
+    # Captures volatility better than simple returns; use as a path quality metric
+    prk_vol = (np.log(h / l) ** 2).rolling(20).mean()
+    
+    # 3. Macro Regime: RUONIA trend to modulate signal sign
+    # Captures interest rate regimes to help with performance consistency
+    ruonia_trend = ruonia.diff(60)
+    regime_mod = np.sign(ruonia_trend)
 
-    # 3. Conviction: Abnormal volume using CS rank to identify institutional flows
-    # Rank volume to identify relative liquidity shocks rather than absolute levels
-    abnormal_v = RANK(v / EMA(v, 60))
+    # 4. Abnormal volume: Modified for lower churn
+    # Reduced lookback to 40 days to improve responsiveness and reduce turnover
+    vol_ma = TS_MEAN(v, 40)
+    rel_vol = v / vol_ma.replace(0.0, np.nan)
+    
+    # 5. Volatility Scaling: Dampen high-risk regimes
+    # Using TS_STD to scale signal intensity by local volatility
+    vol_scale = 1.0 / (TS_STD(ret, 20).replace(0.0, np.nan) + 1e-9)
 
-    # 4. Macro-Interaction: Trend conditioning to reduce style crowding
-    # Differentiate momentum based on sensitivity to foreign exchange regime
-    macro_trend = SLOPE_T(usdrub, 20)
-    combined_trend = price_trend * RANK(macro_trend)
+    # 6. Composite Alpha: Interaction of momentum, volume, and range volatility
+    # Modulated by macro regime and scaled by volatility
+    alpha_raw = (RANK(resid_ret) * RANK(rel_vol)) * regime_mod - RANK(prk_vol)
+    conditioned_alpha = alpha_raw * vol_scale
 
-    # 5. Volatility Normalization: Parkinson-based range dampener
-    # Replace simple mean with a decay-weighted range to capture regimes better
-    range_vol = (h / l).rolling(20).mean()
-    
-    # Apply non-linear dampening: use ZSCORE instead of raw ratio to handle outliers
-    vol_dampener = ZSCORE(range_vol)
-
-    # 6. Composite Alpha
-    # Combine trend, macro, and conviction; penalize by volatility rank
-    # Add gap component for overnight microstructure
-    raw_signal = (combined_trend * abnormal_v) + gap
-    final_signal = raw_signal / (1.0 + vol_dampener)
-
-    # 7. Final Ranking
-    # Cross-sectional ordering pays in a long-only book
-    return RANK(final_signal)+    # 7. Temporal Stability: WMA smoothing for the ranking
+    # WMA(20) offers better signal persistence and lower turnover than DECAYLINEAR
+    return WMA_CN(RANK(conditioned_alpha), 20)
```

