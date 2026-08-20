# Фактор `df835657` — эксперимент exp_22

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
from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core components
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price-VWAP Deviation (Intraday Microstructure)
    # Captures mean-reversion tendencies vs volume-weighted discovery
    dev = (c - vwap) / (c + 1e-9)
    
    # 2. Trend Component (Robust 30-day slope)
    price_trend = SLOPE_T(c, 30)
    
    # 3. Macro Lead-Lag (Decoupling from pure momentum)
    # Captures delayed response to market-wide macro shocks
    lead_lag = price_trend * RANK(mkt_ret.shift(1))

    # 4. Volatility Scaling (Structural 60-day EMA dampener)
    # Replaced 20-day mean with 60-day EMA to capture persistent volatility regimes
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 5. Composite Alpha
    # Combining trend/lead-lag with deviation signal
    raw_signal = (price_trend + lead_lag) - dev
    
    # 6. Final Signal Construction
    # Apply non-linear dampening and smooth to control turnover
    final_signal = raw_signal / (1.0 + vol_dampener)
    
    # DECAYLINEAR(15) provides responsiveness while curbing high-turnover noise
    return DECAYLINEAR(RANK(final_signal), 15)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4328 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4899 | она же до штрафа за оборот |
| `rank_ic` | +0.0149 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2150 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1487 | RankICIR на окне допуска |
| `sharpe_val` | +1.0593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5213 | Calmar там же |
| `mdd_val` | +0.2464 | максимальная просадка там же |
| `b2_sharpe` | +1.9481 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2351 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0419 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.8599 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9917 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9959 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`118ecb48`; explore=`e0af1d09`; inspirations=`4070d689`, `082c4e4c`

## Why this mutation
I introduced a 60-day EMA-based Parkinson volatility dampener to improve drawdown stability and replaced the overnight gap with a VWAP-deviation momentum signal to reduce high-frequency noise and execution costs. The addition of a cross-sectional lead-lag term using lagged market returns provides macro-structural context to improve RankICIR recency while keeping turnover manageable through DECAYLINEAR smoothing.

## Insights used
- The factor_autocorr_raw is 0.972, indicating excessive persistence that inflates turnover costs. The DECAYLINEAR(10) is insufficient; replace with a shorter window or incorporate a non-linear term to increase signal churn.
- The Martin ratio (-2.778) is poor, indicating inconsistent performance over time. The vol_dampener using 20-day mean range is too reactive. Replace with a 60-day EMA to better capture structural volatility regimes.
- The gap component (overnight) is likely too fast for the 3bp execution cost. Shift toward a longer-term intraday signal by using VWAP vs Closing price deviation instead of current raw open/close gap.

## Concrete changes from the parent
1. **Shifted from a short-term overnight gap to a VWAP-to-price deviation signal.** — High-frequency signals often suffer from 3bp execution costs; moving to a VWAP-based deviation captures intraday microstructure more sustainably.
2. **Replaced 20-day mean range volatility with 60-day EMA damping.** — A structural volatility regime filter reduces signal sensitivity to transitory noise, improving drawdown stability and the consistency of the Martin ratio.
3. **Introduced a lead-lag term using lagged market returns.** — Capturing macro-shock delays helps decouple the signal from standard momentum styles and improves responsiveness to regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `df835657` | 7 | evolved | +1.4328 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `118ecb48` | 6 | evolved | +2.8091 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/118ecb48.py
+++ child/df835657.py
@@ -1,35 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, TS_STD, DECAYLINEAR, RANK
+from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant price and volume data for cross-sectional processing
-    # Using high, low, and adj_close to compute volatility and price trends
+    # Extracting core components
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
-    trend = IMAX(h, 30) / 30
+    # 1. Price-VWAP Deviation (Intraday Microstructure)
+    # Captures mean-reversion tendencies vs volume-weighted discovery
+    dev = (c - vwap) / (c + 1e-9)
+    
+    # 2. Trend Component (Robust 30-day slope)
+    price_trend = SLOPE_T(c, 30)
+    
+    # 3. Macro Lead-Lag (Decoupling from pure momentum)
+    # Captures delayed response to market-wide macro shocks
+    lead_lag = price_trend * RANK(mkt_ret.shift(1))
 
-    # 2. Microstructure Signal: Parkinson Range volatility as a proxy for intraday price discovery
-    # This captures price range extremes, providing more robust information than VWAP-based proxies
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    micro_signal = RANK(parkinson)
+    # 4. Volatility Scaling (Structural 60-day EMA dampener)
+    # Replaced 20-day mean with 60-day EMA to capture persistent volatility regimes
+    range_vol = EMA(h / l, 60)
+    vol_dampener = ZSCORE(range_vol)
 
-    # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
-    # This dampens signal intensity for high-risk assets, improving risk-adjusted performance
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaling = 1.0 / (vol + 1e-9)
-
-    # 4. Composite signal creation
-    # Combining trend and microstructure signals, then weighting by volatility
-    # We subtract the micro_signal to counteract momentum overshoot
-    raw_signal = (RANK(trend) - micro_signal) * vol_scaling
-
-    # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
-    # 10-bar DECAYLINEAR increases responsiveness compared to the 20-bar EMA, 
-    # essential for correcting the high autocorrelation of the parent lineage.
-    return DECAYLINEAR(raw_signal, 10)+    # 5. Composite Alpha
+    # Combining trend/lead-lag with deviation signal
+    raw_signal = (price_trend + lead_lag) - dev
+    
+    # 6. Final Signal Construction
+    # Apply non-linear dampening and smooth to control turnover
+    final_signal = raw_signal / (1.0 + vol_dampener)
+    
+    # DECAYLINEAR(15) provides responsiveness while curbing high-turnover noise
+    return DECAYLINEAR(RANK(final_signal), 15)
```

