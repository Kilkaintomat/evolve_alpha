# Фактор `2fdda6d7` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Parkinson vol (20d window) to scale intraday volatility more responsively
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # Intraday pressure normalized by Parkinson range to isolate directional bias
    intraday_pressure = (c - o) / vol_adj
    
    # Overnight Gap component to capture directional overnight information
    overnight_gap = (o / prev_c) - 1
    
    # Amihud-style illiquidity shock proxy
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # Beta Residualization to isolate idiosyncratic skill (60d window)
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # Trend quality using R-squared (20d windows to match faster decay)
    trend_consistency = RSQUARE_T(c, 20)
    
    # Composite Alpha: Combine microstructure, gap, residual, and liquidity shocks.
    # We scale the entire composite by inverse volatility to penalize noisy/risky regimes.
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # Temporal Smoothing: Use EMA(30) to balance turnover and signal persistence.
    smoothed = EMA(vol_scaled_signal, 30)
    
    # Return cross-sectional rank for stable projection into the beta-neutral book.
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2225 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0832 | она же до штрафа за оборот |
| `rank_ic` | +0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2752 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1510 | RankICIR на окне допуска |
| `sharpe_val` | +0.7016 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8196 | Calmar там же |
| `mdd_val` | +0.3431 | максимальная просадка там же |
| `b2_sharpe` | +1.7795 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2224 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0684 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.7188 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57a45479`; explore=`6d4d93e4`; inspirations=`19fc8e7b`, `309389b7`

## Why this mutation
The signal turnover is currently too high and the Martin ratio indicates poor tail-risk management. I am reducing the smoothing window and introducing a volatility-scaling mechanism to stabilize risk-adjusted performance while lowering churn to improve the turnover regularizer.

## Insights used
- [turnover_optimization]
- [risk_management]
- [strategy_mutation]

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 30 bars and switched to EMA for smoother decay.** — High turnover is a performance drag. A shorter, smoother decay window balances information decay with churn reduction.
2. **Scaled alpha by inverse Parkinson volatility.** — Volatility scaling stabilizes risk-adjusted returns by effectively penalizing signals during high-dispersion/high-noise regimes, improving the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2fdda6d7` | 36 | evolved | -0.2225 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57a45479` | 34 | evolved | +0.1157 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b12578d6` | 33 | evolved | -0.2350 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57a45479.py
+++ child/2fdda6d7.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
@@ -9,34 +9,39 @@
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    c_prev = c.shift(1)
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # 1. Microstructure: Parkinson range vol to scale intraday pressure
-    # Parkinson vol is more robust to noise than daily std dev
+    # Parkinson vol (20d window) to scale intraday volatility more responsively
     parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
+    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    
+    # Intraday pressure normalized by Parkinson range to isolate directional bias
     intraday_pressure = (c - o) / vol_adj
     
-    # 2. Overnight information gap
-    # Capturing overnight moves often ignored by purely intraday intraday models
-    gap = (o / c_prev) - 1
+    # Overnight Gap component to capture directional overnight information
+    overnight_gap = (o / prev_c) - 1
     
-    # 3. Beta Residualization to isolate idiosyncratic skill
-    # Using a standard 250-bar window for stable beta estimation
-    beta = REGBETA(ret, mkt, 250)
+    # Amihud-style illiquidity shock proxy
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = ZSCORE(amihud.rolling(20).mean())
+    
+    # Beta Residualization to isolate idiosyncratic skill (60d window)
+    beta = REGBETA(ret, mkt, 60)
     residual = ret - beta.shift(1) * mkt
     
-    # 4. Composite Alpha with non-linear damping
-    # Damping reduces turnover by penalizing noisy extremes in the raw alpha
-    raw = (intraday_pressure + gap + ZSCORE(residual))
-    damped_alpha = np.sign(raw) * (np.abs(raw).pow(0.5))
+    # Trend quality using R-squared (20d windows to match faster decay)
+    trend_consistency = RSQUARE_T(c, 20)
     
-    # 5. Temporal Smoothing
-    # DECAYLINEAR(60) aligns with 126-bar fitness blocks and limits churn
-    smoothed = DECAYLINEAR(damped_alpha, 60)
+    # Composite Alpha: Combine microstructure, gap, residual, and liquidity shocks.
+    # We scale the entire composite by inverse volatility to penalize noisy/risky regimes.
+    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
+    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
     
-    # 6. Final cross-sectional ranking
-    # RANK ensures stable input for the beta-neutral book projection
+    # Temporal Smoothing: Use EMA(30) to balance turnover and signal persistence.
+    smoothed = EMA(vol_scaled_signal, 30)
+    
+    # Return cross-sectional rank for stable projection into the beta-neutral book.
     return RANK(smoothed)
```

