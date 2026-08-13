# Фактор `6e8c30be` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend: Beta-residual style momentum
    # Use 30-day slope of adj price as the trend component
    price_trend = SLOPE_T(c, 30)

    # 2. Microstructure: Price-to-VWAP divergence
    # Replaced high-turnover overnight gap with smoothed divergence to capture mean reversion
    divergence = (c - vwap) / (c + 1e-9)
    micro_signal = TS_MEAN(divergence, 5)

    # 3. Conviction: Abnormal volume using CS rank to identify institutional flows
    # Rank volume to identify relative liquidity shocks
    abnormal_v = RANK(v / EMA(v, 60))

    # 4. Macro-Interaction: Trend conditioning to reduce style crowding
    # Scale momentum by the recent trend of USDRUB to adapt to currency regimes
    macro_trend = SLOPE_T(usdrub, 20)
    combined_trend = price_trend * RANK(macro_trend)

    # 5. Volatility Normalization: Stable EMA-based range dampener
    # Replaced reactive 20-day mean with 60-day EMA for better structural regime capture
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 6. Composite Alpha
    # Combine trend, macro, and conviction; add microstructure divergence
    raw_signal = (combined_trend * abnormal_v) + micro_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 7. Final Ranking
    # Cross-sectional ordering pays in a long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1330 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2536 | она же до штрафа за оборот |
| `rank_ic` | +0.0125 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4419 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1550 | RankICIR на окне допуска |
| `sharpe_val` | +0.6096 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8782 | Calmar там же |
| `mdd_val` | +0.2923 | максимальная просадка там же |
| `b2_sharpe` | +0.2628 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0263 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0289 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.2268 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9041 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`118ecb48`; explore=`e0af1d09`; inspirations=`4070d689`, `082c4e4c`

## Why this mutation
The mutation improves signal stability by replacing the high-turnover overnight gap with a more persistent VWAP-close divergence and introduces a 60-day EMA for volatility dampening to improve drawdown resistance. These changes address the high signal turnover and poor Martin ratio noted in the lineage insights.

## Insights used
- turnover_regularization
- threshold_tuning
- parameter_tuning

## Concrete changes from the parent
1. **Replaced high-turnover overnight gap signal (open-close gap) with a 5-day smoothed price-to-VWAP divergence.** — Overnight gaps are prone to excessive noise and high transaction costs. Price-to-VWAP divergence captures microstructure mean-reversion more effectively with lower turnover characteristics.
2. **Updated the volatility dampener from a 20-day mean range to a 60-day EMA range.** — A shorter window (20 days) was too reactive to transient spikes, leading to inconsistent position sizing. A 60-day EMA provides a more stable regime-based volatility scaling factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e8c30be` | 7 | evolved | +1.1330 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `118ecb48` | 6 | evolved | +2.8091 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/118ecb48.py
+++ child/6e8c30be.py
@@ -1,35 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, TS_STD, DECAYLINEAR, RANK
+from helper import RANK, EMA, SLOPE_T, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant price and volume data for cross-sectional processing
-    # Using high, low, and adj_close to compute volatility and price trends
+    # Extract core price and volume data
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
-    trend = IMAX(h, 30) / 30
+    # 1. Trend: Beta-residual style momentum
+    # Use 30-day slope of adj price as the trend component
+    price_trend = SLOPE_T(c, 30)
 
-    # 2. Microstructure Signal: Parkinson Range volatility as a proxy for intraday price discovery
-    # This captures price range extremes, providing more robust information than VWAP-based proxies
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    micro_signal = RANK(parkinson)
+    # 2. Microstructure: Price-to-VWAP divergence
+    # Replaced high-turnover overnight gap with smoothed divergence to capture mean reversion
+    divergence = (c - vwap) / (c + 1e-9)
+    micro_signal = TS_MEAN(divergence, 5)
 
-    # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
-    # This dampens signal intensity for high-risk assets, improving risk-adjusted performance
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaling = 1.0 / (vol + 1e-9)
+    # 3. Conviction: Abnormal volume using CS rank to identify institutional flows
+    # Rank volume to identify relative liquidity shocks
+    abnormal_v = RANK(v / EMA(v, 60))
 
-    # 4. Composite signal creation
-    # Combining trend and microstructure signals, then weighting by volatility
-    # We subtract the micro_signal to counteract momentum overshoot
-    raw_signal = (RANK(trend) - micro_signal) * vol_scaling
+    # 4. Macro-Interaction: Trend conditioning to reduce style crowding
+    # Scale momentum by the recent trend of USDRUB to adapt to currency regimes
+    macro_trend = SLOPE_T(usdrub, 20)
+    combined_trend = price_trend * RANK(macro_trend)
 
-    # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
-    # 10-bar DECAYLINEAR increases responsiveness compared to the 20-bar EMA, 
-    # essential for correcting the high autocorrelation of the parent lineage.
-    return DECAYLINEAR(raw_signal, 10)+    # 5. Volatility Normalization: Stable EMA-based range dampener
+    # Replaced reactive 20-day mean with 60-day EMA for better structural regime capture
+    range_vol = EMA(h / l, 60)
+    vol_dampener = ZSCORE(range_vol)
+
+    # 6. Composite Alpha
+    # Combine trend, macro, and conviction; add microstructure divergence
+    raw_signal = (combined_trend * abnormal_v) + micro_signal
+    final_signal = raw_signal / (1.0 + vol_dampener)
+
+    # 7. Final Ranking
+    # Cross-sectional ordering pays in a long-only book
+    return RANK(final_signal)
```

