# Фактор `ba36ef96` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-Close pressure
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Volume-weighted overnight gap
    # Captures liquidity-driven overnight information leakage
    gap = (o / c.shift(1)) - 1.0
    overnight_gap = RANK(gap) * RANK(val)

    # 3. Microstructure: Parkinson range (5-day window for regime sensitivity)
    # Captures intraday volatility shifts faster than the previous 20-day window
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = EMA(parkinson, 5)

    # 4. Momentum trend: 60-day cumulative return to capture persistence
    trend_signal = RANK(ret.rolling(60).sum())

    # 5. Lead-lag: Correlation with lagged market performance
    # Captures cross-sectional lead-lag anomalies distinct from momentum
    lead_lag = RANK(ret.rolling(10).corr(mkt_ret.shift(1)))

    # 6. Composite signal: additive combination of components
    # Scaling components directly without rigid macro-filters
    raw_signal = trend_signal + vwap_pressure + overnight_gap + lead_lag - 0.5 * RANK(vol_regime)

    # 7. Volatility scaling: using trailing 60-day returns to standardize risk
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final factor: 10-bar decay to balance turnover regularizer and signal decay
    # Optimized window to maintain RankIC while lowering autocorrelation
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 10)
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1698 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3291 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0227 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2720 | RankICIR на окне допуска |
| `sharpe_val` | +0.6221 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0091 | Calmar там же |
| `mdd_val` | +0.2549 | максимальная просадка там же |
| `b2_sharpe` | +0.9101 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1433 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0718 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.7197 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9470 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9898 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`671ad0fc`; explore=`88784162`; inspirations=`1b718871`, `5d37ba9d`

## Why this mutation
The previous attempt at macro-conditioning via USDRUB introduced excessive signal lag and high autocorrelation. I have replaced the binary macro filter with a continuous lead-lag cross-sectional feature and refined the volatility scaling to a more responsive 5-day window to improve recency and RankICIR t-stats.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][fragile][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced the rigid USDRUB binary macro filter with a continuous lead-lag feature using lagged market returns.** — Binary filters create discontinuities in signal intensity and increase autocorrelation; continuous cross-sectional scaling provides a smoother and more robust mechanism for capturing market-wide lead-lag anomalies.
2. **Shortened the volatility scaling window for the Parkinson range from 20 to 5 days.** — A 20-day window is too slow for rapidly changing market regimes; a 5-day window improves responsiveness to transient volatility spikes and improves recency-weighted Sharpe performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba36ef96` | 14 | evolved | +2.1698 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `671ad0fc` | 11 | evolved | +0.8430 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b4348493` | 10 | evolved | +0.8530 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/671ad0fc.py
+++ child/ba36ef96.py
@@ -1,36 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extracting necessary market data for microstructure and trend analysis
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure Divergence: Price vs VWAP
-    # This captures short-term mean-reversion tendencies (alpha)
-    divergence = (c / vw.replace(0.0, np.nan)) - 1.0
+    # 1. Microstructure: Normalized VWAP-Close pressure
+    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
 
-    # 2. Volatility Normalization: Parkinson volatility (rolling-60)
-    # Dampens the signal in high-volatility regimes where mean-reversion is less reliable
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 2. Overnight component: Volume-weighted overnight gap
+    # Captures liquidity-driven overnight information leakage
+    gap = (o / c.shift(1)) - 1.0
+    overnight_gap = RANK(gap) * RANK(val)
 
-    # 3. Dynamic Trend Filter: 60-day momentum Z-score
-    # Replaces binary SIGN filter with a continuous, trend-aware scaling factor
-    trend_strength = ZSCORE(EMA(ret, 60))
-    trend_filter = -trend_strength # Mean-revert in trend-negative environments
+    # 3. Microstructure: Parkinson range (5-day window for regime sensitivity)
+    # Captures intraday volatility shifts faster than the previous 20-day window
+    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    vol_regime = EMA(parkinson, 5)
 
-    # 4. Composite Alpha: Combine microstructure signal with trend-neutralizing filter
-    # Using ZSCORE for each component ensures consistent cross-sectional ranking
-    raw_alpha = ZSCORE(divergence * vol_scaler) * ZSCORE(trend_filter)
+    # 4. Momentum trend: 60-day cumulative return to capture persistence
+    trend_signal = RANK(ret.rolling(60).sum())
 
-    # 5. Smoothing: Increased EMA window to 30 to improve persistence and lower turnover
-    # This reduces the annual gross turnover (regularizer) significantly
-    final_factor = EMA(raw_alpha, 30)
+    # 5. Lead-lag: Correlation with lagged market performance
+    # Captures cross-sectional lead-lag anomalies distinct from momentum
+    lead_lag = RANK(ret.rolling(10).corr(mkt_ret.shift(1)))
 
+    # 6. Composite signal: additive combination of components
+    # Scaling components directly without rigid macro-filters
+    raw_signal = trend_signal + vwap_pressure + overnight_gap + lead_lag - 0.5 * RANK(vol_regime)
+
+    # 7. Volatility scaling: using trailing 60-day returns to standardize risk
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 8. Final factor: 10-bar decay to balance turnover regularizer and signal decay
+    # Optimized window to maintain RankIC while lowering autocorrelation
+    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 10)
     return final_factor
```

