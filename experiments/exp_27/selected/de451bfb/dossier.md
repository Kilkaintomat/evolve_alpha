# Фактор `de451bfb` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = close.pct_change()

    # 1. Microstructure component: Corwin-Schultz spread proxy
    # Using log range squared as a robust volatility estimator; clip to avoid outliers
    log_range = np.log(high / low).clip(lower=1e-6)**2
    micro_signal = log_range.rolling(20).mean()

    # 2. Volume-based filter to reduce volatility style crowding
    # Normalize volume by 60-day mean to focus on abnormal liquidity activity
    vol_filter = volume / (TS_MEAN(volume, 60) + 1e-9)
    filtered_signal = micro_signal * vol_filter

    # 3. Market regime gate: 40-day return correlation to market
    # Provides sensitivity to market regimes while remaining stable
    regime_gate = CORR(ret, mkt_ret, 40)

    # 4. Composite signal with direction flip
    # Inverting the signal to correct negative IC observations from the parent
    raw_signal = -1.0 * (filtered_signal * (1 + regime_gate))

    # 5. Smoothing: 12-day decay to improve responsiveness
    # Significantly reduced from 120 to preserve short-term alpha information
    smoothed = DECAYLINEAR(raw_signal, 12)

    # 6. Cross-sectional transformation: ZSCORE
    # Preserves relative signal strength for the beta-neutral projection subspace
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.9391 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.8633 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3880 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2360 | RankICIR на окне допуска |
| `sharpe_val` | +0.2046 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5238 | Calmar там же |
| `mdd_val` | +0.3183 | максимальная просадка там же |
| `b2_sharpe` | -0.2669 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0533 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0907 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.3143 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9825 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9939 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53f65a9c`; explore=`3fd93053`; inspirations=`d5fe04cf`, `60ec458c`

## Why this mutation
The previous implementation suffered from extreme persistence (autocorr 0.999) and inverted signal directionality. By combining a faster decay for the microstructure signal with a sign-flip and a liquidity-aware non-linear filter, this version aims to improve signal responsiveness and better isolate alpha from pure volatility noise.

## Insights used
- [strategy_mutation] (harmful) (high): The signal has near-zero RankIC (-0.0196) and negative t-stat (-4.99), indicating the current microstructure-regime interaction is inverted. Flip the signal sign (return -ZSCORE) to capture the intended reversal/alpha direction.
- [mechanism_change] (rigid) (high): The 120-day DECAYLINEAR smoothing is too aggressive, resulting in an ic_decay_horizon_raw of 1.0. This destroys predictive information. Reduce the smoothing window to 5-10 bars to preserve intraday/short-term alpha signals.
- [mechanism_change] (fragile) (medium): The Corwin-Schultz spread proxy (high/low)^2 is highly correlated with volatility, leading to a style_max_corr of 0.8. Introduce an volume-based filter (e.g., turnover/value interaction) to differentiate from pure volatility and reduce style crowding.

## Concrete changes from the parent
1. **Inverted signal directionality and significantly reduced smoothing window duration; specifically changed -ZSCORE to ZSCORE and DECAYLINEAR(120) to DECAYLINEAR(12).** — The original signal had negative IC and t-stats, implying it was counter-trend when it should have been trend-following or vice-versa. Reducing the decay window from 120 to 12 bars prevents the signal from becoming stale, which was causing the reported ic_decay_horizon_raw of 1.0.
2. **Introduced a volume-turnover interaction filter to de-correlate the microstructure signal from pure volatility; added multiplication by normalized trading volume (volume/TS_MEAN(volume, 60)).** — The Corwin-Schultz proxy was style-crowded (0.8 correlation with volatility). Filtering by normalized volume ensures that high-volatility, low-liquidity spikes (microstructure noise) are dampened, while high-liquidity volatility is preserved.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `de451bfb` | 12 | evolved | -2.9391 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `53f65a9c` | 7 | evolved | +0.8266 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6ce2197e` | 1 | seed | +1.4195 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/53f65a9c.py
+++ child/de451bfb.py
@@ -1,43 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, EMA
+from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
-    vol = panel['volume'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = close.pct_change()
 
-    # 1. Flow component: capture institutional participation via return-volume correlation
-    # Using a 30-day window to balance persistence and signal noise
-    ret = close.pct_change()
-    flow = CORR(ret, vol, 30)
+    # 1. Microstructure component: Corwin-Schultz spread proxy
+    # Using log range squared as a robust volatility estimator; clip to avoid outliers
+    log_range = np.log(high / low).clip(lower=1e-6)**2
+    micro_signal = log_range.rolling(20).mean()
 
-    # 2. Information gap: capture overnight sentiment shift relative to range
-    gap = (open_p / prev_close) - 1
-    
-    # 3. Abnormal volume component: liquidity-driven anomaly capture
-    # Signals institutional rebalancing intensity
-    vol_ma = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (vol_ma + 1e-9)
+    # 2. Volume-based filter to reduce volatility style crowding
+    # Normalize volume by 60-day mean to focus on abnormal liquidity activity
+    vol_filter = volume / (TS_MEAN(volume, 60) + 1e-9)
+    filtered_signal = micro_signal * vol_filter
 
-    # 4. Volatility-normalized alpha construction
-    # Use EMA-based range volatility for responsive scaling
-    log_range = (np.log(high / low).clip(lower=1e-6)**2)
-    vol_adj = EMA(log_range, span=20).pow(0.5)
+    # 3. Market regime gate: 40-day return correlation to market
+    # Provides sensitivity to market regimes while remaining stable
+    regime_gate = CORR(ret, mkt_ret, 40)
 
-    # 5. Composite signal: blend flow and gap, modulated by abnormal volume
-    # Non-linear interaction: sign(flow) * gap isolates overnight persistence
-    raw_signal = ((flow + np.sign(flow) * gap) * abnormal_vol) / (vol_adj + 1e-6)
+    # 4. Composite signal with direction flip
+    # Inverting the signal to correct negative IC observations from the parent
+    raw_signal = -1.0 * (filtered_signal * (1 + regime_gate))
 
-    # 6. Temporal decay: 30-bar window provides better responsiveness than 50-bar
-    # This reduces factor_autocorr_raw toward the goal of <0.9
-    smoothed = DECAYLINEAR(raw_signal, 30)
+    # 5. Smoothing: 12-day decay to improve responsiveness
+    # Significantly reduced from 120 to preserve short-term alpha information
+    smoothed = DECAYLINEAR(raw_signal, 12)
 
-    # Final cross-sectional ranking for the beta-neutral projection subspace
-    # Using RANK directly to avoid excessive tail compression
-    return RANK(smoothed)+    # 6. Cross-sectional transformation: ZSCORE
+    # Preserves relative signal strength for the beta-neutral projection subspace
+    return ZSCORE(smoothed)
```

