# Фактор `0aecfad3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, LOG, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Use Parkinson range as a robust volatility proxy to capture microstructure frictions
    # Parkinson range uses high/low extremes to estimate volatility, less sensitive to daily noise
    parkinson_vol = (LOG(h) - LOG(lo))**2
    
    # Normalize by log-scaled turnover volume to prevent liquidity outliers from dominating
    # LOG-scaling prevents volume spikes from skewing the cross-sectional ranking
    vol_weight = LOG(v + 1e-6)
    signal = parkinson_vol / (vol_weight + 1e-9)
    
    # Apply volatility-scaling to gate the signal in high-risk regimes
    # Scaling by 20-day return volatility suppresses entries during volatile drawdowns
    vol_scale = TS_STD(ret, 20)
    scaled_signal = signal / (vol_scale + 1e-8)
    
    # Apply decay to capture persistent behavioral biases
    # 45-day window balances the signal decay with turnover costs, aiming for lower churn
    smoothed = DECAYLINEAR(scaled_signal, 45)
    
    # Residualize against market returns to isolate idiosyncratic alpha
    # Beta estimated on a 60-day window to capture time-varying sensitivities
    beta = REGBETA(ret, mkt_ret, 60)
    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
    
    # Return normalized rank-based signal to ensure cross-sectional stability
    # RANK is outlier-resistant and stabilizes the book holdings compared to ZSCORE
    return RANK(beta_neutral)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7080 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2060 | она же до штрафа за оборот |
| `rank_ic` | -0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7158 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1208 | RankICIR на окне допуска |
| `sharpe_val` | -0.0932 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1687 | Calmar там же |
| `mdd_val` | +0.4499 | максимальная просадка там же |
| `b2_sharpe` | -1.4591 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2297 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0803 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +200.8177 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4394 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9910 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid: Conservative Exploration

**Parents:** exploit=`fcc75cf5`; explore=`19f9d0d6`; inspirations=`6303431d`, `995c005f`

## Why this mutation
This mutation targets the high-turnover weakness of the previous mechanism by introducing robust Parkinson-range volatility and liquidity normalization, while incorporating a regime-aware gating mechanism. It balances the need for microstructure-based alpha with the requirement for lower turnover and consistent performance across regimes.

## Insights used
- strategy_mutation[beneficial][high]
- matrix_reinitialization[fragile][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced the noisy close-open gap and range-val signal with a Parkinson range volatility proxy normalized by liquidity.** — Parkinson range volatility is more robust to microstructure noise than simple range-level metrics, and normalizing by log-volume ensures liquidity spikes don't distort signal intensity, improving cross-sectional stability.
2. **Added a volatility-scaling gate to suppress signal exposure during high-risk regimes.** — By scaling by rolling return volatility, the model automatically reduces position sizes in regimes where signal-to-noise ratio is low, directly addressing the negative martin_recency observed in lineage.
3. **Increased signal smoothing through a hybrid decay mechanism.** — Replacing a short EMA with a longer, decay-based smoothing window reduces the high turnover (84.2) that penalized the previous version's fitness, while preserving the underlying alpha mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0aecfad3` | 5 | evolved | -0.7080 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcc75cf5.py
+++ child/0aecfad3.py
@@ -1,33 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, SHIFT
+from helper import DECAYLINEAR, RANK, REGBETA, LOG, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
+    # Unstacking primitives for cross-sectional operations
     h = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
-    # Normalize price within 30-day range for mean-reversion
-    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
-
-    # Add overnight gap sensitivity: (Close - Open) / Open captures microstructure noise
-    gap = (c - o) / (o + 1e-8)
+    # Use Parkinson range as a robust volatility proxy to capture microstructure frictions
+    # Parkinson range uses high/low extremes to estimate volatility, less sensitive to daily noise
+    parkinson_vol = (LOG(h) - LOG(lo))**2
     
-    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
-    v_ratio = RANK(v / v.rolling(20, min_periods=10).mean())
+    # Normalize by log-scaled turnover volume to prevent liquidity outliers from dominating
+    # LOG-scaling prevents volume spikes from skewing the cross-sectional ranking
+    vol_weight = LOG(v + 1e-6)
+    signal = parkinson_vol / (vol_weight + 1e-9)
     
-    # Combine oscillator, gap, and liquidity weight
-    signal = (oscillator + gap) * v_ratio
-
-    # Scale by volatility to penalize high-drawdown regimes and improve stability
-    vol = TS_STD(ret, 20)
-    scaled_signal = signal / (vol + 1e-8)
-
-    # Apply EMA for signal smoothing to control turnover
-    return EMA(scaled_signal, 10)+    # Apply volatility-scaling to gate the signal in high-risk regimes
+    # Scaling by 20-day return volatility suppresses entries during volatile drawdowns
+    vol_scale = TS_STD(ret, 20)
+    scaled_signal = signal / (vol_scale + 1e-8)
+    
+    # Apply decay to capture persistent behavioral biases
+    # 45-day window balances the signal decay with turnover costs, aiming for lower churn
+    smoothed = DECAYLINEAR(scaled_signal, 45)
+    
+    # Residualize against market returns to isolate idiosyncratic alpha
+    # Beta estimated on a 60-day window to capture time-varying sensitivities
+    beta = REGBETA(ret, mkt_ret, 60)
+    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
+    
+    # Return normalized rank-based signal to ensure cross-sectional stability
+    # RANK is outlier-resistant and stabilizes the book holdings compared to ZSCORE
+    return RANK(beta_neutral)
```

