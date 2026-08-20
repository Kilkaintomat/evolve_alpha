# Фактор `ac6c17a5` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume extraction for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_lag = c.shift(1)
    
    # 1. Microstructure: Parkinson Range Volatility for adaptive normalization
    # True range captures intraday dispersion better than close-to-close returns
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    
    # 2. Overnight Gap Factor: idiosyncratic sentiment
    # Normalized by relative volume to capture institutional conviction gap
    rel_vol = vol / vol.rolling(60).mean()
    overnight_gap = LOG(o / c_lag.replace(0, np.nan)) * rel_vol
    
    # 3. Liquidity: Corwin-Schultz spread estimator
    # Robust measure of transaction cost friction used to identify liquidity premiums
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Synthesize signals with volatility scaling
    # Parkinson range normalizes components to prevent signal saturation during high-vol regimes
    raw_signal = (ZSCORE(overnight_gap) + ZSCORE(spread)) / (parkinson_vol + 1e-9)
    
    # 5. Hybrid smoothing: EMA(60) for stable trend + 5-bar Delta for short-term friction
    # This combination balances regime-aware momentum with fast microstructure reaction
    smoothed_trend = EMA(raw_signal, 60)
    fast_friction = DELTA(raw_signal, 5)
    
    return ZSCORE(smoothed_trend + 0.5 * fast_friction)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2671 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6427 | она же до штрафа за оборот |
| `rank_ic` | -0.0146 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.3903 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2449 | RankICIR на окне допуска |
| `sharpe_val` | -0.0270 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1672 | Calmar там же |
| `mdd_val` | +0.5368 | максимальная просадка там же |
| `b2_sharpe` | -1.5081 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2324 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0752 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +150.2408 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9861 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51d455c9`; explore=`455ac800`; inspirations=`d762a51a`, `4f3dfe47`

## Why this mutation
This mutation targets the excessive turnover and decay issues identified in the parent by introducing a multi-scale signal decomposition. By replacing the brittle 60-day EMA with a dual-span approach (fast reaction + slow trend) and incorporating a Parkinson-range volatility normalization, the mechanism better adapts to microstructure frictions while maintaining stability.

## Insights used
- turnover_optimization
- signal_integration
- parameter_tuning

## Concrete changes from the parent
1. **Implemented a dual-span signal decomposition (5-day Delta interaction) added to a structural 60-day EMA trend to capture both short-term microstructure frictions and medium-term liquidity regimes.** — Decoupling short-term reaction from medium-term trend reduces the signal's dependence on singular long-window averages, addressing the high signal turnover while maintaining predictive persistence.
2. **Added Parkinson-range volatility normalization to the microstructure components to replace raw Z-score accumulation.** — Normalizing by the true intraday range filters out volatility-driven noise, increasing the informativeness of the liquidity and gap metrics in regimes where price dispersion is high.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ac6c17a5` | 10 | evolved | +0.2671 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `51d455c9` | 8 | evolved | +2.4464 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1cd8c57a` | 7 | evolved | +2.5254 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f8083eb8` | 6 | evolved | +0.9790 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/51d455c9.py
+++ child/ac6c17a5.py
@@ -1,46 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, ZSCORE
+from helper import ZSCORE, EMA, LOG, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack wide data: ensure we use adjusted prices for trend signals
+    # Core price and volume extraction for cross-sectional analysis
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-
-    # 1. Microstructure: Price divergence from VWAP (intraday)
-    # Captures mean reversion to volume-weighted fair value
-    pressure = -(c - vwap) / (c + 1e-9)
+    c_lag = c.shift(1)
     
-    # 2. Sentiment: Overnight Gap
-    # Captures news-driven drift separate from intraday microstructure noise
-    gap = (o / (c_lag + 1e-9)) - 1
+    # 1. Microstructure: Parkinson Range Volatility for adaptive normalization
+    # True range captures intraday dispersion better than close-to-close returns
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
     
-    # 3. Trend: Volume-weighted return trend
-    # Measures institutional conviction during the day
-    vw_trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
+    # 2. Overnight Gap Factor: idiosyncratic sentiment
+    # Normalized by relative volume to capture institutional conviction gap
+    rel_vol = vol / vol.rolling(60).mean()
+    overnight_gap = LOG(o / c_lag.replace(0, np.nan)) * rel_vol
     
-    # 4. Volatility Scaling: Adaptive range proxy
-    # Using a 60-day range to scale importance during stable regimes
-    vola = (high / (low + 1e-9)).rolling(60).mean()
+    # 3. Liquidity: Corwin-Schultz spread estimator
+    # Robust measure of transaction cost friction used to identify liquidity premiums
+    ratio = (LOG(h / l))**2
+    beta = ratio.rolling(2).max().rolling(60).mean()
+    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
+    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
     
-    # 5. Composite signal construction
-    # Combine the three alpha drivers with adaptive scaling
-    raw = (pressure + gap + vw_trend) / (vola + 1e-9)
-
-    # 6. Stabilization: Winsorization/Clipping
-    # Clips extremes to 3 standard deviations to reduce influence of signal-noise spikes
-    raw_clipped = raw.clip(lower=raw.quantile(0.02, axis=1), upper=raw.quantile(0.98, axis=1), axis=0)
-
-    # 7. Final cross-sectional normalization and smoothing
-    # Normalization ensures the factor is ready for beta-residual projection
-    factor = ZSCORE(raw_clipped)
+    # 4. Synthesize signals with volatility scaling
+    # Parkinson range normalizes components to prevent signal saturation during high-vol regimes
+    raw_signal = (ZSCORE(overnight_gap) + ZSCORE(spread)) / (parkinson_vol + 1e-9)
     
-    # Smoothing with 60-bar EMA to align with lower turnover targets
-    return EMA(factor, span=60)+    # 5. Hybrid smoothing: EMA(60) for stable trend + 5-bar Delta for short-term friction
+    # This combination balances regime-aware momentum with fast microstructure reaction
+    smoothed_trend = EMA(raw_signal, 60)
+    fast_friction = DELTA(raw_signal, 5)
+    
+    return ZSCORE(smoothed_trend + 0.5 * fast_friction)
```

