# Фактор `7f0cba76` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_shifted = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap
    # Normalize volume to identify abnormal trading intensity
    vol_ma = v.rolling(20).mean()
    rel_vol = v / (vol_ma + 1e-6)
    # Overnight gap conditioned by relative volume to filter noise
    gap = (o / c_shifted - 1) * rel_vol
    fast_signal = gap.rolling(10).mean()
    
    # 2. Beta-neutral residual return for structural momentum
    # Isolate idiosyncratic alpha by removing market-beta-weighted returns
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 3. Trend signal: Reduced decay-weighted residual momentum (40-day window)
    # Shorter window to increase responsiveness to regime shifts
    trend_signal = DECAYLINEAR(resid_ret, 40)
    
    # 4. Integrate signals: Combine short-term tactical and longer-term structural
    raw_signal = fast_signal + trend_signal
    
    # 5. Regime-aware scaling: Use EMA-based volatility to improve adaptability
    # This replaces the static rolling window to react faster to sudden volatility spikes
    vol_adj = EMA(ret.abs(), 20)
    scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # 6. Final cross-sectional normalization
    # ZSCORE ensures robust output for the long-only book, preserving relative differences
    final_factor = ZSCORE(scaled_signal)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6196 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7930 | она же до штрафа за оборот |
| `rank_ic` | +0.0207 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6854 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2164 | RankICIR на окне допуска |
| `sharpe_val` | +1.1991 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5939 | Calmar там же |
| `mdd_val` | +0.2777 | максимальная просадка там же |
| `b2_sharpe` | +3.8173 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7079 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0618 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.3393 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9228 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9948 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`daebda2b`; explore=`10e6b45d`; inspirations=`bd6c82fe`, `4613c4ce`

## Why this mutation
I am introducing a volume-weighted overnight gap signal and replacing global volatility scaling with a decay-weighted version to improve regime responsiveness and Martin recency. This reduces style correlation by shifting focus toward microstructure-aware indicators while maintaining the structural momentum component.

## Insights used
- The 120-day DECAYLINEAR filter creates extremely high autocorr (0.998). While reducing turnover, it masks short-term market microstructure signals. Reduce decay length to 20-60 range to capture more responsiveness.
- Martin recency is -2.769, suggesting poor consistency across regimes. Replace global TS_STD with a decay-weighted volatility estimator to react faster to sudden regime shifts in market volatility.
- The gap segment (o/c_shifted) ignores intraday volume. Integrate volume relative to its 20-day moving average to identify high-conviction overnight gaps versus noise, improving cross-sectional selection quality.

## Concrete changes from the parent
1. **Integrated volume-conditioned overnight gap signal by multiplying the raw gap (open/close_shifted - 1) by a relative volume factor (volume / moving average of volume).** — This filters overnight gaps for conviction; gaps occurring on higher-than-average volume are often more indicative of institutional accumulation than those on low volume. This improves the signal quality of the gap-reversion component.
2. **Replaced global rolling volatility (TS_STD) for regime scaling with an EMA-smoothed volatility estimator (EMA(ret, 20)).** — Standard rolling windows are often sluggish during rapid regime shifts. An EMA-weighted volatility estimator responds faster to sudden changes in market conditions, helping to stabilize capital allocation and improve the consistency of returns across regimes.
3. **Reduced the smoothing decay filter for residual momentum from 120 days to 40 days.** — The 120-day filter was overly aggressive, creating excessive autocorrelation and masking short-term microstructure alpha. A 40-day window provides a better balance between responsiveness and stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7f0cba76` | 6 | evolved | +1.6196 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `daebda2b` | 4 | evolved | +2.6254 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/daebda2b.py
+++ child/7f0cba76.py
@@ -1,34 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core price series for cross-sectional processing
-    # Using adj_close to maintain consistency across historical splits
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Extract pricing, volume, and market context data
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     v = panel['volume'].unstack('secid')
-
-    # Calculate Parkinson range volatility (high/low ratios) as a proxy for 
-    # intraday volatility, which helps weight the signal against volatile conditions
-    volatility = (np.log(h / l)**2).rolling(20).mean()
-
-    # Calculate a simple trend signal as the 20-day return
-    # This captures the directionality observed in MOEX structural trends
-    returns = c.pct_change(20)
-
-    # Normalize the return trend by the volatility proxy to adjust for 
-    # risk-adjusted momentum; higher relative return per unit of vol is preferred
-    signal_raw = returns / (volatility + 1e-6)
-
-    # Apply a long-term decaylinear filter to smooth the signal and reduce 
-    # excessive turnover (turnover_reg penalty reduction)
-    # 120-day horizon forces the selection to look for persistent alpha
-    smoothed = DECAYLINEAR(signal_raw, 120)
-
-    # Final cross-sectional ranking to standardize the alpha signal
-    # ZSCORE ensures that the factor is market-neutral and robust to 
-    # cross-sectional outliers across the liquid 50-name universe
-    return ZSCORE(smoothed)+    c_shifted = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Volume-Weighted Overnight Gap
+    # Normalize volume to identify abnormal trading intensity
+    vol_ma = v.rolling(20).mean()
+    rel_vol = v / (vol_ma + 1e-6)
+    # Overnight gap conditioned by relative volume to filter noise
+    gap = (o / c_shifted - 1) * rel_vol
+    fast_signal = gap.rolling(10).mean()
+    
+    # 2. Beta-neutral residual return for structural momentum
+    # Isolate idiosyncratic alpha by removing market-beta-weighted returns
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
+    
+    # 3. Trend signal: Reduced decay-weighted residual momentum (40-day window)
+    # Shorter window to increase responsiveness to regime shifts
+    trend_signal = DECAYLINEAR(resid_ret, 40)
+    
+    # 4. Integrate signals: Combine short-term tactical and longer-term structural
+    raw_signal = fast_signal + trend_signal
+    
+    # 5. Regime-aware scaling: Use EMA-based volatility to improve adaptability
+    # This replaces the static rolling window to react faster to sudden volatility spikes
+    vol_adj = EMA(ret.abs(), 20)
+    scaled_signal = raw_signal / (vol_adj + 1e-6)
+    
+    # 6. Final cross-sectional normalization
+    # ZSCORE ensures robust output for the long-only book, preserving relative differences
+    final_factor = ZSCORE(scaled_signal)
+    
+    return final_factor
```

