# Фактор `daebda2b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price series for cross-sectional processing
    # Using adj_close to maintain consistency across historical splits
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate Parkinson range volatility (high/low ratios) as a proxy for 
    # intraday volatility, which helps weight the signal against volatile conditions
    volatility = (np.log(h / l)**2).rolling(20).mean()

    # Calculate a simple trend signal as the 20-day return
    # This captures the directionality observed in MOEX structural trends
    returns = c.pct_change(20)

    # Normalize the return trend by the volatility proxy to adjust for 
    # risk-adjusted momentum; higher relative return per unit of vol is preferred
    signal_raw = returns / (volatility + 1e-6)

    # Apply a long-term decaylinear filter to smooth the signal and reduce 
    # excessive turnover (turnover_reg penalty reduction)
    # 120-day horizon forces the selection to look for persistent alpha
    smoothed = DECAYLINEAR(signal_raw, 120)

    # Final cross-sectional ranking to standardize the alpha signal
    # ZSCORE ensures that the factor is market-neutral and robust to 
    # cross-sectional outliers across the liquid 50-name universe
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6254 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6502 | она же до штрафа за оборот |
| `rank_ic` | +0.0322 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8389 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2963 | RankICIR на окне допуска |
| `sharpe_val` | +0.9191 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1577 | Calmar там же |
| `mdd_val` | +0.2880 | максимальная просадка там же |
| `b2_sharpe` | +2.3914 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3896 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1108 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.8962 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9674 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`bb524b06`; explore=`8b9d3c7a`; inspirations=`cf3d1828`, `77afc7ee`

## Why this mutation
Combining high-frequency microstructure intuition with structural trend persistence to address excessive turnover and short decay horizons identified in Parent 2. By replacing the noisy price-gap reversals with a liquidity-normalized trend signal and smoothing, we aim to lower turnover while preserving the unique structural alpha.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The factor has an extremely short ic_decay_horizon_raw (1.9 bars), indicating a very fast signal that fails to survive transaction costs associated with daily rebalancing.
- Factor_autocorr_raw is 0.156, reflecting high volatility in rankings. Applying a time-series smoothing (e.g., SMA_CN or EMA) on the final ranking could reduce turnover and improve net Sharpe.

## Concrete changes from the parent
1. **Transitioned from high-churn intraday price gaps to a medium-term trend signal normalized by relative volatility.** — High churn (turnover) and short IC decay are linked to the fast-frequency price-gap reversals; shifting to a trend-focused signal increases persistence and aligns with structural market dynamics.
2. **Increased signal smoothing window to 120 days using DECAYLINEAR.** — Expanding the decay window lowers the signal turnover regularizer impact and forces the selection process to favor long-standing trends over transient noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `daebda2b` | 4 | evolved | +2.6254 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb524b06.py
+++ child/daebda2b.py
@@ -1,36 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, TS_MEAN, ZSCORE, SHIFT
+import numpy as np
+from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price, volume, and macro series
-    c = panel['close'].unstack('secid')
+    # Unstacking core price series for cross-sectional processing
+    # Using adj_close to maintain consistency across historical splits
+    c = panel['adj_close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
 
-    # 1. Calculate liquidity-weighted price pressure: (Close-Low)/(High-Low)
-    # Adds a stability constant to suppress noise in low-range bars
-    price_pressure = (c - l) / ((h - l) + 1e-6)
+    # Calculate Parkinson range volatility (high/low ratios) as a proxy for 
+    # intraday volatility, which helps weight the signal against volatile conditions
+    volatility = (np.log(h / l)**2).rolling(20).mean()
 
-    # 2. Calculate Amihud-like relative liquidity proxy
-    # Using 20-day mean volume to normalize daily turnover
-    v_norm = v / TS_MEAN(v, 20)
-    signal_raw = price_pressure * v_norm
+    # Calculate a simple trend signal as the 20-day return
+    # This captures the directionality observed in MOEX structural trends
+    returns = c.pct_change(20)
 
-    # 3. Apply smoothing to ensure persistence and reduce signal churn
-    # Increased window to 60 days to align with structural trend horizons
-    smoothed = DECAYLINEAR(signal_raw, 60)
+    # Normalize the return trend by the volatility proxy to adjust for 
+    # risk-adjusted momentum; higher relative return per unit of vol is preferred
+    signal_raw = returns / (volatility + 1e-6)
 
-    # 4. Macro conditioning: binary regime filter based on FX trend
-    # 1.0 if USDRUB is trending up, else -1.0; filters out range-bound noise
-    usd_delta = usd - SHIFT(usd, 20)
-    regime_filter = (usd_delta > 0).astype(float) * 2.0 - 1.0
-    
-    # Apply binary filter to the smoothed signal
-    conditioned = smoothed * regime_filter
+    # Apply a long-term decaylinear filter to smooth the signal and reduce 
+    # excessive turnover (turnover_reg penalty reduction)
+    # 120-day horizon forces the selection to look for persistent alpha
+    smoothed = DECAYLINEAR(signal_raw, 120)
 
-    # 5. Final output: Cross-sectional Z-score for neutral ranking
-    # This ensures the final output is independent of level-based price styles
-    return ZSCORE(conditioned)+    # Final cross-sectional ranking to standardize the alpha signal
+    # ZSCORE ensures that the factor is market-neutral and robust to 
+    # cross-sectional outliers across the liquid 50-name universe
+    return ZSCORE(smoothed)
```

