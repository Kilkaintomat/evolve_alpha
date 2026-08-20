# Фактор `8f13f2d4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Improved VWAP divergence with institutional weighting
    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Residual Momentum with adaptive regime-switching
    # Use 252-day decay for persistence, scaled by inverse of 60-day return volatility
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    vol_regime = TS_STD(ret, 60) + 1e-6
    # Regime-switching coefficient dampens alpha in high-vol environments
    dynamic_coeff = 1.0 / (1.0 + vol_regime)
    momentum = DECAYLINEAR(resid_ret, 252) * dynamic_coeff

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    park = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(park, 252)

    # 4. Integrate signals
    # Combine momentum and microstructure, normalized by volatility
    raw_signal = (momentum - 0.2 * vwap_div) / (np.sqrt(vol_proxy) + 1e-6)
    
    # 5. Apply non-linear squash (tanh) to maintain ranking information without hard truncation
    # This replaces rigid [-3, 3] clipping to preserve tail sensitivity
    squashed_signal = np.tanh(raw_signal)
    
    # 6. Final cross-sectional normalization
    return ZSCORE(squashed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5975 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9823 | она же до штрафа за оборот |
| `rank_ic` | +0.0373 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5785 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1302 | RankICIR на окне допуска |
| `sharpe_val` | +0.6891 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9346 | Calmar там же |
| `mdd_val` | +0.3188 | максимальная просадка там же |
| `b2_sharpe` | +1.2787 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2188 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0707 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +153.9141 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6877 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9243 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`49bf367d`; explore=`43c3d133`; inspirations=`d32b8de0`, `c710e37a`

## Why this mutation
I am combining the most robust components of the parent strategies (residual momentum and VWAP divergence) while introducing a regime-switching coefficient for trend persistence to address the poor Martin_recency. By replacing static coefficients with a volatility-weighted decay and employing a tanh-based squashing function, we stabilize the signal against turnover spikes while preserving structural information.

## Insights used
- High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid. The low rank_ic (0.0295) suggests the signal is noisy. Replace strict clipping with a non-linear squashing function like tanh to preserve ranking information.
- Negative martin_recency (-4.01) indicates inconsistent performance across time blocks. Replace static decay linear weights with a regime-switching coefficient based on recent market volatility levels to adapt to varying market regimes.

## Concrete changes from the parent
1. **Replaced static signal clipping with a tanh-based squashing function.** — Tanh provides a smooth, non-linear mapping that keeps the signal bounded without the brittle artifacts caused by hard truncation, helping maintain better RankIC consistency.
2. **Implemented a regime-switching coefficient for the momentum component based on 60-day rolling return volatility.** — Adapting signal intensity to market volatility regimes directly addresses the poor performance consistency (Martin_recency) by dampening the alpha when market conditions become too erratic for trend-following.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8f13f2d4` | 14 | evolved | +2.5975 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `49bf367d` | 13 | evolved | +2.2651 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `64d429af` | 9 | evolved | +2.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `39977272` | 8 | evolved | +1.3924 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/49bf367d.py
+++ child/8f13f2d4.py
@@ -1,50 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for processing
+    # Unstack base data
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
-    # This captures liquidity pressure more responsively than raw divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
-    # Damps signal in high-vol regimes
-    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_short = DECAYLINEAR(park, 20)
-    vol_long = DECAYLINEAR(park, 120)
-    vol_ts = vol_short / (vol_long + 1e-6)
+    # 1. Microstructure: Improved VWAP divergence with institutional weighting
+    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
 
-    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
-    # Captures idiosyncratic skill while adapting to commodity-driven macro cycles
+    # 2. Residual Momentum with adaptive regime-switching
+    # Use 252-day decay for persistence, scaled by inverse of 60-day return volatility
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
-    brent_trend = (brent / brent.shift(60)) - 1.0
-    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))
+    vol_regime = TS_STD(ret, 60) + 1e-6
+    # Regime-switching coefficient dampens alpha in high-vol environments
+    dynamic_coeff = 1.0 / (1.0 + vol_regime)
+    momentum = DECAYLINEAR(resid_ret, 252) * dynamic_coeff
 
-    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
-    # Replaces the lagging Amihud filter with a more responsive decay-weighted spread
-    spread = np.log(high / low)
-    liq_filter = DECAYLINEAR(spread, 30)
+    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
+    park = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(park, 252)
 
-    # 5. Integrated Alpha Construction
-    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
-    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
-    final_signal = raw_signal * RANK(-liq_filter)
-
-    # 6. Final cross-sectional normalization and clipping to reduce noise
-    # Clipping to [-3, 3] prevents extreme outliers from dictating the daily book
-    clean_signal = np.clip(final_signal, -3, 3)
-    return ZSCORE(clean_signal)+    # 4. Integrate signals
+    # Combine momentum and microstructure, normalized by volatility
+    raw_signal = (momentum - 0.2 * vwap_div) / (np.sqrt(vol_proxy) + 1e-6)
+    
+    # 5. Apply non-linear squash (tanh) to maintain ranking information without hard truncation
+    # This replaces rigid [-3, 3] clipping to preserve tail sensitivity
+    squashed_signal = np.tanh(raw_signal)
+    
+    # 6. Final cross-sectional normalization
+    return ZSCORE(squashed_signal)
```

