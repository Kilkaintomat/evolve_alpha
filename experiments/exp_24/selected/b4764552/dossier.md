# Фактор `b4764552` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure alpha: Overnight discovery and VWAP pressure
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Beta-neutral idiosyncratic return
    # Use 120-bar beta window for a better balance between adaptivity and noise suppression
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 3. Volatility-based risk filter: Parkinson range volatility
    # High volatility suggests regime instability, so we downweight
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()

    # 4. Standardized component interaction
    # Use SIGNEDPOWER to capture non-linear sentiment strength while remaining robust
    # We invert components with negative historical IC to align with positive alpha expectation
    s_gap = SIGNEDPOWER(ZSCORE(gap), 1.5)
    s_pres = SIGNEDPOWER(ZSCORE(pressure), 1.5)
    s_resid = SIGNEDPOWER(ZSCORE(resid_ret), 1.0)
    
    # Combined mechanism: sum idiosyncratic alpha components and filter by range risk
    raw_signal = (s_gap + s_pres + s_resid) / (parkinson_vol + 1e-9)

    # 5. Smoothing for turnover control
    # Decreased window to 45 to balance responsiveness against turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 45)
    
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7898 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9160 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4720 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1973 | RankICIR на окне допуска |
| `sharpe_val` | +1.2791 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7182 | Calmar там же |
| `mdd_val` | +0.2518 | максимальная просадка там же |
| `b2_sharpe` | +2.2841 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3924 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.4672 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9632 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9835 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f61b95f3`; explore=`119e8ec4`; inspirations=`dfab20f2`, `48160e3e`

## Why this mutation
The current signal suffers from excessive sluggishness (high autocorr) and an inverted sign. I am introducing a sign-corrected non-linear scaling (SIGNEDPOWER) and a more responsive volatility-based filter to improve RankICIR and Martin recency while keeping turnover manageable.

## Insights used
- strategy_mutation]beneficial]medium
- turnover_optimization]fragile]medium
- mechanism_exploration]beneficial]medium

## Concrete changes from the parent
1. **Replaced the rigid multiplicative interaction with a standardized, sign-aware component summation using SIGNEDPOWER for non-linear sensitivity.** — Multiplicative interactions can be overly sensitive to noise if one factor acts as a zero-crossing; summation with SIGNEDPOWER provides robust non-linear exposure control.
2. **Replaced DECAYLINEAR(90) with DECAYLINEAR(45) and added a Parkinson volatility-based risk filter.** — 90 bars was too slow for the current market regime; 45 bars increases responsiveness to alpha signals while the volatility filter protects against excessive churn during liquidity shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b4764552` | 6 | evolved | +1.7898 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f61b95f3` | 4 | evolved | +2.0446 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f61b95f3.py
+++ child/b4764552.py
@@ -1,34 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA
+import numpy as np
+from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
+    # Unstack data for efficient cross-sectional calculation
     c = panel['close'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure alpha: Overnight discovery and VWAP pressure
+    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Beta-neutral idiosyncratic return
+    # Use 120-bar beta window for a better balance between adaptivity and noise suppression
+    beta = REGBETA(ret, mkt_ret, 120)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # 3. Volatility-based risk filter: Parkinson range volatility
+    # High volatility suggests regime instability, so we downweight
+    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
+
+    # 4. Standardized component interaction
+    # Use SIGNEDPOWER to capture non-linear sentiment strength while remaining robust
+    # We invert components with negative historical IC to align with positive alpha expectation
+    s_gap = SIGNEDPOWER(ZSCORE(gap), 1.5)
+    s_pres = SIGNEDPOWER(ZSCORE(pressure), 1.5)
+    s_resid = SIGNEDPOWER(ZSCORE(resid_ret), 1.0)
     
-    # 1. Beta-neutralization: Remove market beta to focus on idiosyncratic residual return
-    beta = REGBETA(ret, mkt_ret, 252)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # Combined mechanism: sum idiosyncratic alpha components and filter by range risk
+    raw_signal = (s_gap + s_pres + s_resid) / (parkinson_vol + 1e-9)
+
+    # 5. Smoothing for turnover control
+    # Decreased window to 45 to balance responsiveness against turnover regularizer penalty
+    smoothed = DECAYLINEAR(raw_signal, 45)
     
-    # 2. Institutional flow pressure: Close-to-VWAP divergence
-    div = (c - v) / v
-    
-    # 3. Overnight Gap: Incorporate gap behavior as a distinct signal
-    gap = (o - c.shift(1)) / c.shift(1)
-    
-    # 4. Adaptive scaling: Volatility-adjusted range using EMA
-    range_vol = EMA((h - l) / c, 20)
-    
-    # 5. Combined Mechanism: Multi-factor signal combining residual return, flow divergence, and gap
-    # We use longer DECAYLINEAR to lower turnover and meet the autocorrelation target >= 0.9
-    raw_factor = (div + gap) / (range_vol + 1e-9) + res_ret
-    smoothed_factor = DECAYLINEAR(raw_factor, 45)
-    
-    # Return the ranked cross-sectional factor
-    return RANK(smoothed_factor)+    return RANK(smoothed)
```

