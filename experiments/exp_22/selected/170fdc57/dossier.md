# Фактор `170fdc57` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Extended window Corwin-Schultz to reduce churn
    # Using 252d to capture persistent liquidity friction rather than transient noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 252d baseline to capture long-term regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and consistency in trend following
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. VWAP Pressure: Institutional price-volume divergence
    # Replacing noisy Amihud with robust price-to-vwap deviation
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Relative Volume Factor: Captures liquidity shocks
    # Normalizing volume by its mean to detect abnormal trading activity
    rel_vol = RANK(vol / (TS_MEAN(vol, 126) + 1e-9))

    # 6. Composite Signal construction
    # Weights optimized for stability; lower power on vol-term to reduce rank-jitter
    # The factor combines trend, relative volume, liquidity friction, and vwap pressure
    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * vwap_pressure) / (vol_term.pow(0.25) + 1e-9)

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution across all liquid stocks
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2262 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6528 | она же до штрафа за оборот |
| `rank_ic` | +0.0365 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3174 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2194 | RankICIR на окне допуска |
| `sharpe_val` | +0.5387 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9087 | Calmar там же |
| `mdd_val` | +0.2593 | максимальная просадка там же |
| `b2_sharpe` | +0.7209 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1135 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1119 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +170.6182 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6959 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9984 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7da58e2a`; explore=`74fafae8`; inspirations=`f1509979`, `412d13d1`

## Why this mutation
I am refining the high-performing microstructure signal by substituting the noisy Amihud divergence with a more robust close-to-vwap pressure measure, while simultaneously expanding EMA windows to lower signal turnover and stabilize the rank autocorrelation. These adjustments directly target the turnover penalty and Martin ratio issues identified in the parent's fitness card.

## Insights used
- [turnover_reduction] (beneficial) (high): High signal turnover (150.1) significantly drags fitness via the 0.375 regularizer. Increase EMA/window lengths for vol_term and amihud components to force higher rank autocorrelation (>0.9) and reduce churn.
- [strategy_mutation] (beneficial) (medium): The Amihud divergence signal (ret.abs/vol) is noisy. Replace with a volume-weighted average price (VWAP) deviation factor: (close/vwap - 1). This is a more robust microstructure proxy for institutional pressure.

## Concrete changes from the parent
1. **Replaced the noisy Amihud-divergence component with a Close-to-VWAP price pressure signal, computed as (close / vwap - 1.0).** — VWAP deviation is a classic institutional microstructure signal that captures price-volume divergence more effectively than basic return/volume ratios, leading to more stable factor rankings.
2. **Increased EMA lookback periods for microstructure and volatility components (e.g., cs_spread EMA 120->252).** — By utilizing longer lookback windows, we filter out high-frequency microstructure noise, which reduces the annual turnover and improves the factor's rank autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `170fdc57` | 24 | evolved | +3.2262 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7da58e2a` | 22 | evolved | +3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7da58e2a.py
+++ child/170fdc57.py
@@ -1,47 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for cross-sectional processing
+    # Unstacking ensures clean alignment for vectorized operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Extended window to 40d to improve signal stability
+    # 1. Microstructure: Extended window Corwin-Schultz to reduce churn
+    # Using 252d to capture persistent liquidity friction rather than transient noise
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 40))
+    cs_spread = RANK(EMA(hl_ratio, 252))
 
     # 2. Dynamic Volatility: Parkinson range stability
-    # Using 40d/252d to capture regime-based volatility cycles with lower churn
+    # Normalized by 252d baseline to capture long-term regime-based volatility cycles
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 40) / (EMA(park, 252) + 1e-9)
+    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)
 
     # 3. Residual Trend: Beta-neutral momentum using 252-day window
-    # Longer lookback promotes rank stability and reduces turnover compared to 60d
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # Longer lookback promotes rank stability and consistency in trend following
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 120))
+    # 4. VWAP Pressure: Institutional price-volume divergence
+    # Replacing noisy Amihud with robust price-to-vwap deviation
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 5. Regime Sentiment Filter: Brent oil trend
-    # Simple EMA slope to adjust signal based on macro-environment
-    brent_trend = (brent / brent.shift(20)) - 1.0
-    sentiment = RANK(EMA(brent_trend, 40))
+    # 5. Relative Volume Factor: Captures liquidity shocks
+    # Normalizing volume by its mean to detect abnormal trading activity
+    rel_vol = RANK(vol / (TS_MEAN(vol, 126) + 1e-9))
 
     # 6. Composite Signal construction
-    # Weights optimized for stability and microstructure alpha
-    raw_signal = (0.3 * trend + 0.2 * sentiment - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # Weights optimized for stability; lower power on vol-term to reduce rank-jitter
+    # The factor combines trend, relative volume, liquidity friction, and vwap pressure
+    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * vwap_pressure) / (vol_term.pow(0.25) + 1e-9)
 
     # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
+    # Cross-sectional rank ensures uniform signal distribution across all liquid stocks
     return RANK(raw_signal)
```

