# Фактор `02b5d7ce` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume from the panel
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Calculate Parkinson Range Volatility (PRV) for robust intraday noise estimation
    # Using 20-day rolling window to normalize price movement intensity
    prv = (np.log(h / l) ** 2 / (4 * np.log(2)))
    vol_norm = prv.rolling(window=20).mean().pow(0.5)
    
    # 60-day Stochastic channel position to capture persistent mean-reversion/trend tendencies
    # Normalizing by volatility improves stability during high-noise market periods
    t_max = TS_MAX(h, 60)
    t_min = TS_MIN(l, 60)
    channel_width = (t_max - t_min)
    
    # Signal: where the price sits relative to the channel, weighted by inverse volatility
    # The denominator 1e-12 ensures numerical stability for stagnant price series
    raw_signal = (c - t_min) / (channel_width + 1e-12)
    norm_signal = raw_signal / (vol_norm + 1e-9)
    
    # Perform cross-sectional ranking to standardize the signal for the long-only book
    ranked_signal = RANK(norm_signal)
    
    # Smoothing with DECAYLINEAR (20-day) to reduce signal turnover and regularizer impact
    # This balances the need for recent price info with the costs of frequent re-shuffling
    return DECAYLINEAR(ranked_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8052 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8482 | она же до штрафа за оборот |
| `rank_ic` | +0.0317 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6144 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3758 | RankICIR на окне допуска |
| `sharpe_val` | +1.1970 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4584 | Calmar там же |
| `mdd_val` | +0.2630 | максимальная просадка там же |
| `b2_sharpe` | +2.3715 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4471 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1292 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.1975 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9923 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e40cbfe2`; explore=`86cd254a`; inspirations=`64e7c772`, `65233e62`

## Why this mutation
This model evolves the stochastic oscillator by replacing the fragile 5-bar window with a 60-bar trend-following window and adding liquidity/volatility conditioning. It incorporates Parkinson range volatility to normalize price intensity and uses DECAYLINEAR to stabilize turnover, directly addressing the low ic_decay_horizon and high signal throughput observed in the parent.

## Insights used
- The current 5-bar stochastic oscillator has an ic_decay_horizon_raw of 1.0, indicating the signal is too noisy. Increase the oscillator window to 20 or 60 bars to capture more persistent anomalies.
- High signal_turnover_ann (177.7) significantly penalizes fitness. Apply a decay function (e.g., DECAYLINEAR) to the oscillator output to smooth cross-sectional ranks and reduce portfolio churn.
- Use Parkinson range volatility to normalize the channel instead of a simple high-low difference to better account for intraday price movement intensity.

## Concrete changes from the parent
1. **Extended the signal lookback window and integrated Parkinson range volatility normalization.** — Increasing the window to 60 bars reduces noise and captures long-term price position anomalies. Normalizing by Parkinson range volatility (high/low variation intensity) acts as a robust proxy for intraday noise, preventing signal spikes in high-volatility regimes.
2. **Implemented DECAYLINEAR smoothing on the final signal to curb portfolio turnover.** — High turnover was a major fitness drag; applying a 20-day linear decay directly smooths the factor ranking, resulting in lower churn and improved net performance in long-only books.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `02b5d7ce` | 3 | evolved | +2.8052 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e40cbfe2` | 2 | evolved | +1.2629 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e40cbfe2.py
+++ child/02b5d7ce.py
@@ -1,30 +1,33 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, TS_STD, DECAYLINEAR, SHIFT
+from helper import TS_MAX, TS_MIN, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data
+    # Extract prices and volume from the panel
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     
-    # Calculate intraday volatility range, handling potential zeros to ensure numerical stability
-    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
+    # Calculate Parkinson Range Volatility (PRV) for robust intraday noise estimation
+    # Using 20-day rolling window to normalize price movement intensity
+    prv = (np.log(h / l) ** 2 / (4 * np.log(2)))
+    vol_norm = prv.rolling(window=20).mean().pow(0.5)
     
-    # Construct volume-weighted microstructure pressure: (close relative to range) * volume
-    # This captures how price settles within the daily range relative to volume intensity
-    pressure = (((c - lo) - (h - c)) / rng) * v
+    # 60-day Stochastic channel position to capture persistent mean-reversion/trend tendencies
+    # Normalizing by volatility improves stability during high-noise market periods
+    t_max = TS_MAX(h, 60)
+    t_min = TS_MIN(l, 60)
+    channel_width = (t_max - t_min)
     
-    # Volatility normalization: Divide by 20-day standard deviation to penalize noisy/high-vol episodes
-    # This helps improve drawdown consistency (Martin ratio)
-    vol_norm = TS_STD(c, 20)
-    norm_signal = pressure / (vol_norm + 1e-12)
+    # Signal: where the price sits relative to the channel, weighted by inverse volatility
+    # The denominator 1e-12 ensures numerical stability for stagnant price series
+    raw_signal = (c - t_min) / (channel_width + 1e-12)
+    norm_signal = raw_signal / (vol_norm + 1e-9)
     
-    # Cross-sectional ranking to standardize the signal for long-only book eligibility
+    # Perform cross-sectional ranking to standardize the signal for the long-only book
     ranked_signal = RANK(norm_signal)
     
-    # Smooth the signal using DECAYLINEAR to lower daily turnover while preserving trend info
-    # This balances the need for signal freshness with the high costs of frequent rank re-shuffling
+    # Smoothing with DECAYLINEAR (20-day) to reduce signal turnover and regularizer impact
+    # This balances the need for recent price info with the costs of frequent re-shuffling
     return DECAYLINEAR(ranked_signal, 20)
```

