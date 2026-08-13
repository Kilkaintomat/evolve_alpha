# Фактор `38bba9a5` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap with Log Volume Conviction (Rank normalized)
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    # Smooth with 60d EMA to capture trend while reducing churn
    gap_signal = RANK(EMA(gap_conviction, 60))
    
    # 2. Intraday Price Pressure (Mean Reversion Component, Rank normalized)
    pressure = RANK((close / (vwap + 1e-9)) - 1.0)
    
    # 3. Microstructure friction estimator (Corwin-Schultz, Rank normalized)
    # Smoothed with 252-day EMA for better structural stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    # Long horizon smoothing stabilizes the structural friction signal
    spread_signal = RANK(EMA(spread.clip(0, 1), 252))
    
    # 4. Composite Alpha Generation
    # Decouple signals: use independent components with equal weights for robustness
    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * spread_signal)
    
    # 5. Final normalization for cross-sectional ranking
    # ZSCORE ensures stable downstream beta-neutral book construction
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3182 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6614 | она же до штрафа за оборот |
| `rank_ic` | -0.0025 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.5760 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1611 | RankICIR на окне допуска |
| `sharpe_val` | +0.2624 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3943 | Calmar там же |
| `mdd_val` | +0.4642 | максимальная просадка там же |
| `b2_sharpe` | -0.2566 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0542 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0165 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +137.3085 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7988 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`5d22257d`; inspirations=`4f08f7e3`, `965869f9`

## Why this mutation
The current signal suffers from extreme turnover and volatility noise due to excessive coupling of short-term and structural components. I decoupled these primitives and introduced rank-based normalization for individual factors to ensure the combiner operates on comparable distributions, aiming to mitigate the high turnover penalty while retaining predictive signals.

## Insights used
- turnover_reduction
- mechanism_overshadowing
- strategy_mutation

## Concrete changes from the parent
1. **Decoupled microstructure friction from momentum components to prevent noise amplification; specifically separated Corwin-Schultz spread from intraday pressure.** — High-churn momentum signals were previously multiplying the liquidity-spread proxy, nullifying its structural stability. Decoupling allows for independent smoothing, which reduces turnover.
2. **Implemented rank-based normalization for individual alpha components before combination; specifically replacing raw arithmetic with RANK().** — Standardizes components to a uniform distribution, preventing outliers in volatility or liquidity metrics (like Corwin-Schultz) from dominating the final alpha rank.
3. **Increased smoothing horizons for low-frequency structural components; specifically moving from 60-day to 252-day EMA for the microstructure component.** — Long-term liquidity signals should be persistent. Using a 252-day EMA enforces this persistence and reduces churn, directly addressing the signal_turnover_ann issue.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `38bba9a5` | 16 | evolved | +0.3182 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28430cd5.py
+++ child/38bba9a5.py
@@ -1,41 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_CORR, TS_MEAN
+from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price/volume primitives
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Measures transient liquidity shocks using high/low price ratios
-    ratio = (np.log(h / l))**2
+    # Unstack base data for vectorized cross-sectional computation
+    close = panel['close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Overnight Gap with Log Volume Conviction (Rank normalized)
+    vol_mean = TS_MEAN(volume, 60)
+    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
+    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
+    # Smooth with 60d EMA to capture trend while reducing churn
+    gap_signal = RANK(EMA(gap_conviction, 60))
+    
+    # 2. Intraday Price Pressure (Mean Reversion Component, Rank normalized)
+    pressure = RANK((close / (vwap + 1e-9)) - 1.0)
+    
+    # 3. Microstructure friction estimator (Corwin-Schultz, Rank normalized)
+    # Smoothed with 252-day EMA for better structural stability
+    ratio = (LOG(high / low))**2
     beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
+    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
     spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
-
-    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
-    # Adding this complements intraday spread data
-    gap = (o / c.shift(1)) - 1.0
-
-    # 3. Relationship Strength: Short-window correlation (15d) for transient anomalies
-    # Captures volume-price conviction in the liquidity regime
-    mid = (h + l) / 2
-    adv20 = TS_MEAN(val, 20)
-    conviction = TS_CORR(mid, adv20, 15)
-
-    # 4. Alpha Synthesis: Combine friction with overnight gaps and conviction
-    # Friction (spread) acts as the anomaly magnitude, gap/conviction as filters
-    raw_signal = (conviction * spread) + gap
-
-    # 5. Smoothing: Faster 15d EMA reduces lag and improves RankIC
-    # Balanced to preserve signal without excessive turnover
-    smoothed = EMA(raw_signal, 15)
-
-    # Final cross-sectional rank for stable beta-neutral book positioning
-    return RANK(smoothed)+    # Long horizon smoothing stabilizes the structural friction signal
+    spread_signal = RANK(EMA(spread.clip(0, 1), 252))
+    
+    # 4. Composite Alpha Generation
+    # Decouple signals: use independent components with equal weights for robustness
+    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * spread_signal)
+    
+    # 5. Final normalization for cross-sectional ranking
+    # ZSCORE ensures stable downstream beta-neutral book construction
+    return ZSCORE(raw_signal)
```

