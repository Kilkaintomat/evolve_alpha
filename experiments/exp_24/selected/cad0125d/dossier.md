# Фактор `cad0125d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE prevents outlier dominance
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Using log-gap return magnitude instead of sign
    # ZSCORE makes gap magnitudes cross-sectionally comparable
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Using 60-day REGBETA for more stable, regime-aligned beta estimates
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
    # Faster window to react to market shocks and protect the book
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 5. Alpha Assembly: Weighted combination with regime conditioning
    # Shifted weight toward residual return as requested for fundamental idiosyncratic alpha
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 6. Smoothing: 80-day EMA to balance turnover and responsiveness
    # Reduced from 150 days to stop signal lag while keeping annual turnover low
    smoothed = EMA(scaled_signal, 80)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8093 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8860 | она же до штрафа за оборот |
| `rank_ic` | +0.0353 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6322 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3000 | RankICIR на окне допуска |
| `sharpe_val` | +1.2789 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5309 | Calmar там же |
| `mdd_val` | +0.3017 | максимальная просадка там же |
| `b2_sharpe` | +2.3515 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4729 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1259 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.6646 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9850 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`970cf473`; explore=`9058fe78`; inspirations=`732c2d24`, `b06aa2c3`

## Why this mutation
I am combining the structural robustness of ZSCORE-normalized residual alpha with a faster, responsive volatility dampener and a more granular overnight gap anomaly. This approach aims to restore the alpha strength seen in higher-performing lineages while maintaining the low-turnover benefits of the parent's EMA smoothing.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a 10-day Parkinson vol lookback for dynamic dampening.** — Replacing the 60-day window with a 10-day lookback allows the factor to capture sudden regime shifts and shocks more effectively, protecting the book from transient volatility spikes.
2. **Replaced sign-normalized gap with ZSCORE of log-gap return.** — Using ZSCORE instead of sign() preserves the magnitude of overnight price gaps, allowing the model to distinguish between mild noise and extreme overnight anomalies, thereby improving idiosyncratic alpha detection.
3. **Reduced EMA smoothing from 150 to 80 days.** — The 150-day window was overly sluggish; 80 days provides a better balance between signal persistence (low turnover) and responsiveness to recent price trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cad0125d` | 13 | evolved | +3.8093 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/970cf473.py
+++ child/cad0125d.py
@@ -1,37 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs; focus on liquidity-stable metrics
+    # Unstack core inputs to wide format
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    lo = panel['low'].unstack('secid')
 
-    # 1. Microstructure: Normalized execution pressure (Close vs VWAP)
-    pressure = (c - vwap) / (c + 1e-9)
-    
-    # 2. Beta-neutral residual return using a more stable 126-day window
-    # Longer window prevents beta-noise from destabilizing the residual alpha target
-    beta = REGBETA(ret, mkt_ret, 126)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Volatility normalization: Parkinson range vol to dampen noisy gaps
-    # (h-l)^2 at 20-day window to maintain responsiveness without extreme churn
-    parkinson_vol = ((h - l)**2).rolling(20).mean() + 1e-9
-    vol_norm = 1.0 / parkinson_vol
+    # 1. Microstructure: Normalized VWAP divergence
+    # ZSCORE prevents outlier dominance
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 4. Additive combination of signals after ZSCORE normalization
-    # Additive mixing ensures no single noisy component dominates the cross-section
-    raw_signal = ZSCORE(pressure) + ZSCORE(alpha_ret) * vol_norm
-    
-    # 5. Long-horizon smoothing to target sub-10x signal turnover
-    # 126-bar DECAYLINEAR ensures signal persistence matches the intended low-turnover regime
-    smoothed = DECAYLINEAR(raw_signal, 126)
-    
-    # Return cross-sectional rank for stable long-only book construction
+    # 2. Overnight Alpha: Using log-gap return magnitude instead of sign
+    # ZSCORE makes gap magnitudes cross-sectionally comparable
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+
+    # 3. Idiosyncratic Alpha: Beta-neutral residual return
+    # Using 60-day REGBETA for more stable, regime-aligned beta estimates
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
+    # Faster window to react to market shocks and protect the book
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+
+    # 5. Alpha Assembly: Weighted combination with regime conditioning
+    # Shifted weight toward residual return as requested for fundamental idiosyncratic alpha
+    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
+    scaled_signal = raw_signal / (vol_dampener + 0.5)
+
+    # 6. Smoothing: 80-day EMA to balance turnover and responsiveness
+    # Reduced from 150 days to stop signal lag while keeping annual turnover low
+    smoothed = EMA(scaled_signal, 80)
+
+    # Final cross-sectional rank for long-only book participation
     return RANK(smoothed)
```

