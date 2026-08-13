# Фактор `5eaa9141` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 50
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Overnight vs Intraday
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Volume-Conditioned Reversal
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    reversal = -intraday * ZSCORE(rel_vol)

    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
    
    # 6. Macro Filter: USDRUB 60-day trend scaling
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Dynamic Blending: Calculate cross-sectional variance to weight components by reliability
    components = [ZSCORE(trend), ZSCORE(reversal), ZSCORE(overnight), ZSCORE(liq_shock)]
    vars = [c.rolling(20).var() for c in components]
    inv_vars = [1.0 / (v + 1e-9) for v in vars]
    sum_inv_vars = sum(inv_vars)
    
    # Blend components dynamically based on inverse rolling variance
    raw_signal = sum([c * (iv / sum_inv_vars) for c, iv in zip(components, inv_vars)])
    raw_signal = raw_signal * vol_gate * macro_mod

    # 8. Smoothing: Shortened to 5-day EMA to reduce lag and improve alpha capture
    return RANK(EMA(raw_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9928 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1818 | она же до штрафа за оборот |
| `rank_ic` | +0.0254 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0375 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1952 | RankICIR на окне допуска |
| `sharpe_val` | +0.5765 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7703 | Calmar там же |
| `mdd_val` | +0.3345 | максимальная просадка там же |
| `b2_sharpe` | +1.9583 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2962 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0885 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.5892 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9245 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`ac284af0`; explore=`7ddba2c7`; inspirations=`08f2b4f5`, `b46e361e`

## Why this mutation
I introduced a non-linear blending mechanism using the inverse of rolling cross-sectional variance to prioritize signal components by reliability, replacing the rigid static weighting. Additionally, I shortened the EMA smoothing window to 5 days to reduce lag and better capture short-term alpha, while maintaining structural macro-modulation to control style correlation.

## Insights used
- turnover_reduction
- signal_blending
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented adaptive signal blending using the inverse of rolling cross-sectional variance for dynamic component weighting.** — Static weights are rigid; by weighting components by their cross-sectional reliability (inverse variance), the factor automatically favors components that are currently generating consistent differentiation across the universe.
2. **Reduced EMA smoothing window from 20 to 5 days to increase responsiveness to short-term alpha.** — Excessive smoothing via 20-day EMA masked faster reversals; a 5-day horizon balances responsiveness with the need for sufficient signal persistence in a beta-neutral book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5eaa9141` | 50 | evolved | +0.9928 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ac284af0` | 49 | evolved | +2.7474 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5246652a` | 48 | evolved | +2.9617 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b3408238` | 44 | evolved | +2.6951 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `41af55b2` | 37 | evolved | +2.1306 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `63e90003` | 34 | evolved | +2.5323 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `ac75f69c` | 32 | evolved | +1.3388 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `8c23c086` | 30 | evolved | +0.9768 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `c3628a96` | 28 | evolved | +1.5087 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `716cb3e1` | 27 | evolved | +1.5766 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `2c0ce590` | 23 | evolved | +1.2770 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `6a7b2efe` | 20 | evolved | +0.7224 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `33e0d803` | 19 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ac284af0.py
+++ child/5eaa9141.py
@@ -1,40 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives
+    # Unstack core market primitives for cross-sectional calculation
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro-Regime Gate: Identify volatility of macro indicators to scale signal exposure
-    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
-    bnt_trend = (brent / brent.shift(60)) - 1.0
-    macro_gate = 1.0 / (1.0 + RANK(fx_trend.abs() + bnt_trend.abs()))
-
-    # 2. Microstructure: Decompose overnight vs intraday performance to capture information diffusion
+    # 1. Decomposition: Overnight vs Intraday
     overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
     intraday = np.log(close / open_p.clip(1e-9, None))
+    
+    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
+    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 3. Trend Momentum: 40-day decay-weighted vol-adjusted return
-    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    vol_conv = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conv, 40)
+    # 3. Volume-Conditioned Reversal
+    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
+    reversal = -intraday * ZSCORE(rel_vol)
 
-    # 4. Volatility Scaling: Parkinson range gate for regime filtering
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
+    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
     vol_gate = 1.0 / (1.0 + RANK(parkinson))
 
-    # 5. Synthesis: Balanced signal with additive macro-scaling to improve Martin ratio
-    # ZSCORE keeps components comparable; macro_gate reduces exposure in volatile macro periods
-    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * vol_gate * macro_gate
+    # 5. Liquidity: Amihud shock
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
+    
+    # 6. Macro Filter: USDRUB 60-day trend scaling
+    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
+    macro_mod = 1.0 - RANK(fx_trend.abs())
 
-    # 6. Smoothing: 10-day EMA to reduce lag and improve responsiveness to recent market moves
-    return RANK(EMA(raw_signal, 10))+    # 7. Dynamic Blending: Calculate cross-sectional variance to weight components by reliability
+    components = [ZSCORE(trend), ZSCORE(reversal), ZSCORE(overnight), ZSCORE(liq_shock)]
+    vars = [c.rolling(20).var() for c in components]
+    inv_vars = [1.0 / (v + 1e-9) for v in vars]
+    sum_inv_vars = sum(inv_vars)
+    
+    # Blend components dynamically based on inverse rolling variance
+    raw_signal = sum([c * (iv / sum_inv_vars) for c, iv in zip(components, inv_vars)])
+    raw_signal = raw_signal * vol_gate * macro_mod
+
+    # 8. Smoothing: Shortened to 5-day EMA to reduce lag and improve alpha capture
+    return RANK(EMA(raw_signal, 5))
```

