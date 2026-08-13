# Фактор `0d92a8b9` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: prices and volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Abnormal Volume: volume / 60-day EMA to capture institutional flow
    # Using EMA as a responsive baseline for volume surges
    abnormal_vol = v / (EMA(v, 60) + 1e-9)

    # 2. Parkinson Volatility: Intraday range volatility as a structural risk component
    # Parkinson range volatility captures intraday liquidity friction better than returns
    hl_ratio = np.log(h / l) ** 2
    parkinson = hl_ratio / (4 * np.log(2))
    rel_vol = parkinson / (EMA(parkinson, 60) + 1e-9)

    # 3. Non-linear interaction: Combine liquidity and volatility
    # Use signed power to amplify the tails of the liquidity-volatility signal
    # This interaction filters pressure by actual flow significance vs volatility regime
    raw_signal = ZSCORE(abnormal_vol) * np.sign(ZSCORE(rel_vol)) * (ZSCORE(rel_vol).abs() ** 0.5)

    # 4. Persistence Optimization: Extend decay to 40 days
    # Balancing responsiveness against the need for longer signal persistence
    # to survive T+1 execution lag and reduce turnover
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 5. Final Ranking for the cross-section
    # Return the cross-sectional rank for the long-only harness
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1145 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1962 | она же до штрафа за оборот |
| `rank_ic` | -0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.7820 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2249 | RankICIR на окне допуска |
| `sharpe_val` | +0.3608 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5190 | Calmar там же |
| `mdd_val` | +0.4072 | максимальная просадка там же |
| `b2_sharpe` | -0.8375 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1230 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0061 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.6978 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9751 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9921 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a72fdc76`; explore=`62ab01e9`; inspirations=`0b6eb808`, `92876d1c`

## Why this mutation
This mutation preserves the robust abnormal volume signal while replacing the noisy mean-reversion logic with a Parkinson-based range-volatility component. By integrating a non-linear interaction between liquidity and volatility, we aim to capture regime-dependent microstructure alpha while improving the signal's information decay horizon.

## Insights used
- [alpha_interaction][fragile][medium]
- [logic_mutation][beneficial][high]
- [information_decay][harmful][high]

## Concrete changes from the parent
1. **Replaced return-based mean-reversion with Parkinson volatility relative to a 60-day EMA.** — Return-based mean reversion is prone to noise and regime-dependent slippage; Parkinson volatility captures structural risk premia which are more persistent and distinct from price momentum.
2. **Introduced a non-linear interaction between liquidity (abnormal volume) and volatility (Parkinson) using exponentiation.** — Linear combinations often fail to capture the high-convexity shocks in liquidity; using signed power allows for more aggressive tail-signal weighting while maintaining signal stability.
3. **Increased the smoothing window of the final alpha to 40 days using DECAYLINEAR.** — To combat the short ic_decay_horizon of 3.1, a slightly longer decay window enforces a more robust information horizon that survives the T+1 execution lag better.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d92a8b9` | 24 | evolved | +0.1145 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a72fdc76` | 13 | evolved | -0.3350 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a72fdc76.py
+++ child/0d92a8b9.py
@@ -1,43 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, TS_MEAN, EMA, REGBETA
+import numpy as np
+from helper import ZSCORE, RANK, DECAYLINEAR, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
+    # Unpack primitives: prices and volume
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure: Price-Range normalized price pressure
-    # Using (H-L) to normalize for intraday volatility, preventing outlier dominance
-    range_vol = (h - l).replace(0, 1e-9)
-    price_pressure = ((c - vwap) / range_vol).clip(-5, 5)
-    
-    # 2. Volume-based anomaly: Abnormal volume pressure
-    # Focus on liquidity exhaustion events
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
-    liquidity_alpha = price_pressure * abnormal_vol
-    
-    # 3. Overnight component: Gap return
-    # Standard opening gap signal for early-day information diffusion
-    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
-    
-    # 4. Fusion: Combined signal with focus on price-pressure efficiency
-    # Higher weight on liquidity_alpha (price-pressure * vol) for higher RankIC
-    raw_alpha = 0.7 * ZSCORE(liquidity_alpha) + 0.3 * ZSCORE(gap)
-    
-    # 5. Market-Neutralization
-    # Filter beta to isolate idiosyncratic stock alpha component (residualization)
-    beta = REGBETA(raw_alpha, mkt_ret, 250)
-    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
-    
-    # 6. Smoothing: 30-bar EMA for responsive signal churn
-    # Faster window (30 vs 90) to increase information decay horizon match
-    smoothed_alpha = EMA(residual_alpha, 30)
-    
+    v = panel['volume'].unstack('secid')
+
+    # 1. Abnormal Volume: volume / 60-day EMA to capture institutional flow
+    # Using EMA as a responsive baseline for volume surges
+    abnormal_vol = v / (EMA(v, 60) + 1e-9)
+
+    # 2. Parkinson Volatility: Intraday range volatility as a structural risk component
+    # Parkinson range volatility captures intraday liquidity friction better than returns
+    hl_ratio = np.log(h / l) ** 2
+    parkinson = hl_ratio / (4 * np.log(2))
+    rel_vol = parkinson / (EMA(parkinson, 60) + 1e-9)
+
+    # 3. Non-linear interaction: Combine liquidity and volatility
+    # Use signed power to amplify the tails of the liquidity-volatility signal
+    # This interaction filters pressure by actual flow significance vs volatility regime
+    raw_signal = ZSCORE(abnormal_vol) * np.sign(ZSCORE(rel_vol)) * (ZSCORE(rel_vol).abs() ** 0.5)
+
+    # 4. Persistence Optimization: Extend decay to 40 days
+    # Balancing responsiveness against the need for longer signal persistence
+    # to survive T+1 execution lag and reduce turnover
+    smoothed_alpha = DECAYLINEAR(raw_signal, 40)
+
+    # 5. Final Ranking for the cross-section
+    # Return the cross-sectional rank for the long-only harness
     return RANK(smoothed_alpha)
```

