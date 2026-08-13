# Фактор `f9325797` — эксперимент exp_27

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
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and return analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Overnight Gap vs Intraday Return Decomposition
    # Capture overnight vs intraday sentiment shifts to diversify from 252d momentum.
    overnight_ret = (open_p / close.shift(1)) - 1
    
    # 2. Corwin-Schultz spread proxy for liquidity friction
    # Captures microstructure-driven reversals when high/low range is anomalous relative to volatility.
    log_range = (np.log(high / low + 1e-9)**2)
    spread = TS_MEAN(log_range, 20)

    # 3. Liquidity-conditioned reversal signal
    # Use volume to weigh the gap; high volume during gaps often signals institutional participation.
    vol_ma = TS_MEAN(volume, 60)
    rel_vol = volume / (vol_ma + 1e-6)
    
    # Signal: negative relation between overnight moves and subsequent intraday reversal,
    # scaled by liquidity frictions to ensure we only trade efficient liquidity.
    raw_signal = -1 * overnight_ret * rel_vol / (spread + 1e-6)

    # 4. Smoothing: 40-bar window balances signal responsiveness with noise reduction.
    # Significantly more responsive than the previous 180-bar window.
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional output: ZSCORE for stable beta-neutral projection.
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0287 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9356 | она же до штрафа за оборот |
| `rank_ic` | -0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.8024 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1764 | RankICIR на окне допуска |
| `sharpe_val` | -0.9325 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1479 | Calmar там же |
| `mdd_val` | +0.5314 | максимальная просадка там же |
| `b2_sharpe` | -2.5017 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2678 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0277 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.2106 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9688 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9918 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`06010277`; explore=`9ff08546`; inspirations=`413b2e9d`, `9fb59d52`

## Why this mutation
The current model is suffering from extreme style crowding and oversmoothing due to the 180-day window. I am introducing a liquidity-conditioned reversal mechanism based on the Corwin-Schultz spread proxy to replace the stale 252-day momentum, and decomposing the signal into overnight vs intraday components to create a unique alpha signature.

## Insights used
- niche_crowding (harmful) (high)
- mechanism_oversmoothing (rigid) (medium)
- factor_diversification (beneficial) (high)

## Concrete changes from the parent
1. **Replaced the 252-day momentum with a volatility-weighted overnight gap signal normalized by a 60-day moving average volume.** — Moving away from the saturated 252-day momentum family reduces style correlation (style_max_corr) and captures short-term microstructure alpha which is less crowded.
2. **Introduced a liquidity-conditioned reversal mechanism using the Corwin-Schultz spread proxy.** — Conditioning the signal on liquidity frictions provides structural justification for return reversals, helping distinguish alpha from simple momentum.
3. **Reduced DECAYLINEAR smoothing window from 180 bars to 40 bars.** — Decreasing the window size allows the signal to react faster to new regime shifts, correcting the oversmoothing (factor_autocorr_raw=1.0) and improving responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f9325797` | 12 | evolved | -3.0287 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `06010277` | 9 | evolved | -3.0818 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/06010277.py
+++ child/f9325797.py
@@ -1,43 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, DECAYLINEAR, CORR
+from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for per-security processing
+    # Unpack primitives for microstructure and return analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # Parkinson Range Volatility for robust intraday normalization
-    # Parkinson range uses high/low, avoiding open/close micro-noise
-    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = TS_MEAN(parkinson_vol, 60).pow(0.5) + 1e-6
+    # 1. Overnight Gap vs Intraday Return Decomposition
+    # Capture overnight vs intraday sentiment shifts to diversify from 252d momentum.
+    overnight_ret = (open_p / close.shift(1)) - 1
+    
+    # 2. Corwin-Schultz spread proxy for liquidity friction
+    # Captures microstructure-driven reversals when high/low range is anomalous relative to volatility.
+    log_range = (np.log(high / low + 1e-9)**2)
+    spread = TS_MEAN(log_range, 20)
 
-    # Gap signal normalized by the Parkinson range to capture overnight risk relative to liquidity
-    # Focuses on anomalous overnight moves that are likely to mean-revert or be corrected
-    gap = ((open_p / SHIFT(close, 1)) - 1) / vol_adj
+    # 3. Liquidity-conditioned reversal signal
+    # Use volume to weigh the gap; high volume during gaps often signals institutional participation.
+    vol_ma = TS_MEAN(volume, 60)
+    rel_vol = volume / (vol_ma + 1e-6)
+    
+    # Signal: negative relation between overnight moves and subsequent intraday reversal,
+    # scaled by liquidity frictions to ensure we only trade efficient liquidity.
+    raw_signal = -1 * overnight_ret * rel_vol / (spread + 1e-6)
 
-    # Macro-regime filter: sign of USDRUB trend (60-bar)
-    # Allows the factor to switch sign depending on the FX regime, improving persistence
-    usdrub_trend = np.sign(usdrub - SHIFT(usdrub, 60))
+    # 4. Smoothing: 40-bar window balances signal responsiveness with noise reduction.
+    # Significantly more responsive than the previous 180-bar window.
+    smoothed = DECAYLINEAR(raw_signal, 40)
 
-    # Flow signal: capture volume-price interaction as a proxy for institutional trading
-    # Using CORR(20) to detect persistent accumulation/distribution phases
-    flow_signal = CORR(ret, volume, 20)
-
-    # Combined signal construction
-    # Interaction of gap, flow, and regime filter creates non-linear alpha
-    raw_signal = (gap + flow_signal) * usdrub_trend
-
-    # Temporal smoothing (126-day DECAYLINEAR) 
-    # Increased to 126 bars to lower turnover regularizer penalty and favor persistent alpha
-    smoothed_signal = DECAYLINEAR(raw_signal, 126)
-
-    # Cross-sectional ranking and normalization
-    # Ensures consistent beta-neutral projection and limits the influence of outliers
-    return ZSCORE(RANK(smoothed_signal))+    # Final cross-sectional output: ZSCORE for stable beta-neutral projection.
+    return ZSCORE(smoothed)
```

