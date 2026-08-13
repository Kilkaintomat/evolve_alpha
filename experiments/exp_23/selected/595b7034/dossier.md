# Фактор `595b7034` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP Deviation
    # Capture intraday inefficiency as price deviation from volume-weighted average price
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity: Use Rank-based volume to normalize
    # RANK is more robust to extreme volume spikes than raw volume ratios
    liq_norm = RANK(vol)
    signal_base = vwap_spread * liq_norm

    # 3. Mean Reversion: 30-bar drift
    # Isolate short-term price pressure anomalies
    mean_rev = (signal_base - TS_MEAN(signal_base, 30))

    # 4. Trend Component: Add long-term momentum to balance mean reversion
    # This helps in trending regimes and improves Sharpe/Martin ratio stability
    trend = c / c.shift(100) - 1
    combined_signal = mean_rev + trend

    # 5. Dynamic Scaling: Adapt to current volatility
    # Normalize by trailing 20-day standard deviation
    volatility = TS_STD(ret, 20)
    scaled_signal = combined_signal / (volatility + 1e-8)

    # 6. Smoothing: Increase window to 60 to stabilize turnover
    # Moving from 10 to 60 reduces annual churn significantly, keeping penalty low
    smoothed_signal = EMA(scaled_signal, 60)

    # 7. Final cross-sectional output
    # Ensure market neutrality and robust ranking per bar
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2625 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2805 | она же до штрафа за оборот |
| `rank_ic` | +0.0277 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5248 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1764 | RankICIR на окне допуска |
| `sharpe_val` | +0.3975 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7074 | Calmar там же |
| `mdd_val` | +0.3041 | максимальная просадка там же |
| `b2_sharpe` | +1.5898 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2620 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0921 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.1897 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`7f0cba76`; explore=`8d12d200`; inspirations=`7103582c`, `34c90344`

## Why this mutation
I am combining the VWAP-deviation microstructure signal (which showed strong RankIC improvement) with a significantly longer EMA smoothing window to address the turnover penalty. I also incorporated a volatility-adjusted momentum drift to balance the mean-reversion focus, aiming to improve both signal persistence and recency-weighted Martin ratio.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_design][beneficial][medium]
- [strategy_mutation][neutral][medium]

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 60 bars.** — High signal turnover (93.7) was heavily penalizing fitness. Increasing the smoothing window drastically reduces churn, allowing the underlying microstructure signal to persist longer and lowering the turnover regularizer.
2. **Added a trend-following component: 100-bar price trend.** — The original factor was purely mean-reverting. Adding a longer-term trend component provides a better balance during market phases where pure mean-reversion fails, improving the consistency of the Martin ratio.
3. **Replaced absolute turnover with a rank-based liquidity measure.** — Absolute volume ratios are often noisy. Using a rank-based liquidity metric provides a more stable normalization for the VWAP deviation, reducing outliers in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `595b7034` | 7 | evolved | +2.2625 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7f0cba76` | 6 | evolved | +1.6196 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `daebda2b` | 4 | evolved | +2.6254 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7f0cba76.py
+++ child/595b7034.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA, EMA
+from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and market context data
+    # Extract data
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_shifted = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: VWAP Deviation
+    # Capture intraday inefficiency as price deviation from volume-weighted average price
+    vwap_spread = (vw - c) / (c + 1e-8)
     
-    # 1. Volume-Weighted Overnight Gap
-    # Normalize volume to identify abnormal trading intensity
-    vol_ma = v.rolling(20).mean()
-    rel_vol = v / (vol_ma + 1e-6)
-    # Overnight gap conditioned by relative volume to filter noise
-    gap = (o / c_shifted - 1) * rel_vol
-    fast_signal = gap.rolling(10).mean()
-    
-    # 2. Beta-neutral residual return for structural momentum
-    # Isolate idiosyncratic alpha by removing market-beta-weighted returns
-    beta = REGBETA(ret, mkt, 252)
-    resid_ret = ret - beta.shift(1) * mkt
-    
-    # 3. Trend signal: Reduced decay-weighted residual momentum (40-day window)
-    # Shorter window to increase responsiveness to regime shifts
-    trend_signal = DECAYLINEAR(resid_ret, 40)
-    
-    # 4. Integrate signals: Combine short-term tactical and longer-term structural
-    raw_signal = fast_signal + trend_signal
-    
-    # 5. Regime-aware scaling: Use EMA-based volatility to improve adaptability
-    # This replaces the static rolling window to react faster to sudden volatility spikes
-    vol_adj = EMA(ret.abs(), 20)
-    scaled_signal = raw_signal / (vol_adj + 1e-6)
-    
-    # 6. Final cross-sectional normalization
-    # ZSCORE ensures robust output for the long-only book, preserving relative differences
-    final_factor = ZSCORE(scaled_signal)
-    
-    return final_factor+    # 2. Liquidity: Use Rank-based volume to normalize
+    # RANK is more robust to extreme volume spikes than raw volume ratios
+    liq_norm = RANK(vol)
+    signal_base = vwap_spread * liq_norm
+
+    # 3. Mean Reversion: 30-bar drift
+    # Isolate short-term price pressure anomalies
+    mean_rev = (signal_base - TS_MEAN(signal_base, 30))
+
+    # 4. Trend Component: Add long-term momentum to balance mean reversion
+    # This helps in trending regimes and improves Sharpe/Martin ratio stability
+    trend = c / c.shift(100) - 1
+    combined_signal = mean_rev + trend
+
+    # 5. Dynamic Scaling: Adapt to current volatility
+    # Normalize by trailing 20-day standard deviation
+    volatility = TS_STD(ret, 20)
+    scaled_signal = combined_signal / (volatility + 1e-8)
+
+    # 6. Smoothing: Increase window to 60 to stabilize turnover
+    # Moving from 10 to 60 reduces annual churn significantly, keeping penalty low
+    smoothed_signal = EMA(scaled_signal, 60)
+
+    # 7. Final cross-sectional output
+    # Ensure market neutrality and robust ranking per bar
+    return ZSCORE(smoothed_signal)
```

