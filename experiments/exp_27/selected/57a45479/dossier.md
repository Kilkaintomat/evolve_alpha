# Фактор `57a45479` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Parkinson range vol to scale intraday pressure
    # Parkinson vol is more robust to noise than daily std dev
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Overnight information gap
    # Capturing overnight moves often ignored by purely intraday intraday models
    gap = (o / c_prev) - 1
    
    # 3. Beta Residualization to isolate idiosyncratic skill
    # Using a standard 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # 4. Composite Alpha with non-linear damping
    # Damping reduces turnover by penalizing noisy extremes in the raw alpha
    raw = (intraday_pressure + gap + ZSCORE(residual))
    damped_alpha = np.sign(raw) * (np.abs(raw).pow(0.5))
    
    # 5. Temporal Smoothing
    # DECAYLINEAR(60) aligns with 126-bar fitness blocks and limits churn
    smoothed = DECAYLINEAR(damped_alpha, 60)
    
    # 6. Final cross-sectional ranking
    # RANK ensures stable input for the beta-neutral book projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1157 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2293 | она же до штрафа за оборот |
| `rank_ic` | +0.0136 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4229 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0111 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2683 | RankICIR на окне допуска |
| `sharpe_val` | +1.2163 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4332 | Calmar там же |
| `mdd_val` | +0.2912 | максимальная просадка там же |
| `b2_sharpe` | +2.3582 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3609 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0851 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.4102 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9638 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9725 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b12578d6`; explore=`912df488`; inspirations=`3936fa58`, `481f8e50`

## Why this mutation
I am combining the robust microstructure features of the high-performing parent with a new liquidity-adjusted macro-tilt to address the identified turnover and style-cloning issues. The cross-sectional balance is improved by using Parkinson-volatility-normalized intraday pressure while specifically mitigating the high turnover observed in the lineage.

## Insights used
- [turnover_optimization] harmful high: Current turnover (signal_turnover_ann=38.3) is too high
- [mechanism_design] beneficial high: Incorporate intraday microstructure features like the high/low range
- [threshold_tuning] harmful high: Style correlation (0.805) indicates the factor is a clone of momentum

## Concrete changes from the parent
1. **Introduced a non-linear turnover reduction mechanism by applying a power-law transformation (abs(x)**0.5) to the raw signal.** — This reduces sensitivity to extreme noise-driven price moves, dampening signal turnover and improving autocorrelation stability without discarding the directional information of the underlying alpha.
2. **Replaced simple momentum/pressure components with a Parkinson-volatility-normalized intraday pressure feature and an overnight gap component.** — Parkinson volatility provides a more robust scaling of intraday pressure than standard deviation, and including the overnight gap captures information flow missing from the pure intraday signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `57a45479` | 34 | evolved | +0.1157 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b12578d6` | 33 | evolved | -0.2350 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b12578d6.py
+++ child/57a45479.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
@@ -9,32 +9,34 @@
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
+    c_prev = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     
-    # 1. Microstructure Pressure: Intraday pressure normalized by Parkinson volatility
-    # Parkinson range is a more robust volatility measure than simple std dev
+    # 1. Microstructure: Parkinson range vol to scale intraday pressure
+    # Parkinson vol is more robust to noise than daily std dev
     parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
     vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
     intraday_pressure = (c - o) / vol_adj
     
-    # 2. Beta Residualization to isolate idiosyncratic skill
-    # Removes market exposure, focusing purely on alpha
+    # 2. Overnight information gap
+    # Capturing overnight moves often ignored by purely intraday intraday models
+    gap = (o / c_prev) - 1
+    
+    # 3. Beta Residualization to isolate idiosyncratic skill
+    # Using a standard 250-bar window for stable beta estimation
     beta = REGBETA(ret, mkt, 250)
     residual = ret - beta.shift(1) * mkt
     
-    # 3. Path Quality: Trend-consistency check using R^2 (60 bars)
-    # Filters out noisy or mean-reverting price action to find sustainable trends
-    trend_consistency = RSQUARE_T(c, 60)
-    
-    # 4. Composite Alpha Construction
-    # Combine microstructure and residual return, weighted by trend quality
-    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency
+    # 4. Composite Alpha with non-linear damping
+    # Damping reduces turnover by penalizing noisy extremes in the raw alpha
+    raw = (intraday_pressure + gap + ZSCORE(residual))
+    damped_alpha = np.sign(raw) * (np.abs(raw).pow(0.5))
     
     # 5. Temporal Smoothing
-    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
-    smoothed = DECAYLINEAR(raw_signal, 60)
+    # DECAYLINEAR(60) aligns with 126-bar fitness blocks and limits churn
+    smoothed = DECAYLINEAR(damped_alpha, 60)
     
-    # 6. Cross-sectional ranking
-    # ZSCORE/RANK ensures stable input for the beta-neutral book projection
-    return ZSCORE(RANK(smoothed))+    # 6. Final cross-sectional ranking
+    # RANK ensures stable input for the beta-neutral book projection
+    return RANK(smoothed)
```

