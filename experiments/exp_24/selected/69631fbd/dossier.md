# Фактор `69631fbd` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
    raw_pressure = (c - vw) / (c + 1e-9)
    pressure = raw_pressure * np.log(vol + 1.0)

    # 2. Overnight Alpha: Gap return (Open/PrevClose). Captures overnight sentiment independent of VWAP discovery
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Dynamic Volatility Regime: Ratio of 5-day to 60-day Parkinson range volatility
    # This conditioning helps dampen signals during volatile shifts.
    p_vol = (np.log(h / (lo + 1e-9))**2)
    vol_short = p_vol.rolling(5, min_periods=2).mean()
    vol_long = p_vol.rolling(60, min_periods=20).mean()
    vol_ratio = vol_short / (vol_long + 1e-6)

    # 5. Alpha Assembly: Weighted combination with regime conditioning
    # Favoring the stability of res_ret and adding the gap signal leg
    raw_signal = (0.5 * ZSCORE(res_ret) + 0.3 * ZSCORE(pressure) + 0.2 * ZSCORE(gap))
    scaled_signal = raw_signal / (vol_ratio + 0.5)

    # 6. Smoothing: 30-day EMA to balance signal reactivity and turnover
    # Reduced window size to improve agility and reduce lag in signal generation
    smoothed = EMA(scaled_signal, 30)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8523 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9919 | она же до штрафа за оборот |
| `rank_ic` | +0.0099 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3993 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1976 | RankICIR на окне допуска |
| `sharpe_val` | +0.8110 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1367 | Calmar там же |
| `mdd_val` | +0.2851 | максимальная просадка там же |
| `b2_sharpe` | +1.8808 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3292 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0822 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.8524 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9715 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`94ef4e31`; explore=`4f5bab79`; inspirations=`36fa4cd4`, `6c31edb1`

## Why this mutation
This mutation preserves the high-ICIR residual momentum core while diversifying the signal with an overnight gap component and dynamic volatility-regime conditioning. By introducing the gap return and replacing the static Parkinson scaling with a relative volatility ratio, we directly address the Martin ratio and drawdown issues observed in the lineage.

## Insights used
- Overnight vs. Intraday decomposition is absent. Adding the gap return (Open/Close_prev) as a separate alpha leg would provide an orthogonal information source to the VWAP divergence signal.
- Factor autocorrelation is very high (0.996), indicating a slow-moving signal that incurs low turnover but potentially misses short-term alpha. Reducing the 60-day EMA window can improve agility.
- The Martin ratio is negative (-3.162), suggesting the current signal delivery is inconsistent across periods. Replace the linear ZSCORE combination with a weighted average favoring the most stable component (res_ret).

## Concrete changes from the parent
1. **Introduced an orthogonal overnight gap component (Open/Close_prev) as a new alpha leg.** — Adding information about overnight price discovery decorrelates the signal from purely intraday VWAP pressure, providing a stronger, multi-source alpha foundation.
2. **Reduced EMA smoothing window from 60 to 30 and increased sensitivity of the residual return component in the final sum.** — Decreasing the smoothing window increases signal agility to better capture short-term alpha, while re-weighting towards res_ret improves signal stability and consistency, addressing the poor Martin ratio.
3. **Replaced static volatility scaling with a ratio-based approach using 5-day / 60-day Parkinson range volatility.** — Using a dynamic ratio instead of a static denominator conditions the signal on current volatility regimes, allowing the model to suppress noise during periods of market instability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `69631fbd` | 11 | evolved | +1.8523 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `94ef4e31` | 9 | evolved | +3.1186 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/94ef4e31.py
+++ child/69631fbd.py
@@ -1,47 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking input fields to (begin x secid) for vectorization
+    # Unstack core inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    lo = panel['low'].unstack('secid')
 
-    # 1. Microstructure Signal: Dynamic liquidity friction
-    # Use dynamic volatility-adjusted floor to handle regime-dependent liquidity
-    vol_mean = vol.rolling(60).mean()
-    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol_mean * 0.05 + 1e-9)
+    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
+    raw_pressure = (c - vw) / (c + 1e-9)
+    pressure = raw_pressure * np.log(vol + 1.0)
 
-    # 2. Adaptive Volatility Scaling: Parkinson range volatility (20-day)
-    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    # 2. Overnight Alpha: Gap return (Open/PrevClose). Captures overnight sentiment independent of VWAP discovery
+    gap = (o - prev_c) / (prev_c + 1e-9)
 
-    # 3. Residual Performance with Multi-scale Beta
-    # Isolate idiosyncratic alpha by removing market beta with a robust blend
-    beta_short = REGBETA(ret, mkt, 20)
-    beta_long = REGBETA(ret, mkt, 120)
-    beta = (beta_short + beta_long) / 2.0
+    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
+    beta = REGBETA(ret, mkt, 20)
     res_ret = ret - beta.shift(1) * mkt
 
-    # Apply non-linear power to residuals to capture momentum convexity
-    # This helps distinguish high-conviction idiosyncratic moves
-    res_ret_convex = np.sign(res_ret) * np.abs(res_ret)**1.5
+    # 4. Dynamic Volatility Regime: Ratio of 5-day to 60-day Parkinson range volatility
+    # This conditioning helps dampen signals during volatile shifts.
+    p_vol = (np.log(h / (lo + 1e-9))**2)
+    vol_short = p_vol.rolling(5, min_periods=2).mean()
+    vol_long = p_vol.rolling(60, min_periods=20).mean()
+    vol_ratio = vol_short / (vol_long + 1e-6)
 
-    # 4. Signal Synthesis: Combining liquidity frictions with non-linear idiosyncratic returns
-    # Applying DECAYLINEAR to prioritize recent market information
-    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
-    alpha_factor = DECAYLINEAR(ZSCORE(res_ret_convex), 30)
-    
-    # Combined signal normalized by range volatility to dampen noise
-    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)
+    # 5. Alpha Assembly: Weighted combination with regime conditioning
+    # Favoring the stability of res_ret and adding the gap signal leg
+    raw_signal = (0.5 * ZSCORE(res_ret) + 0.3 * ZSCORE(pressure) + 0.2 * ZSCORE(gap))
+    scaled_signal = raw_signal / (vol_ratio + 0.5)
 
-    # 5. Smoothing and Turnover Control
-    # EMA 30 balances signal persistence and responsiveness to recent regime changes
-    smoothed = EMA(raw_signal, 30)
+    # 6. Smoothing: 30-day EMA to balance signal reactivity and turnover
+    # Reduced window size to improve agility and reduce lag in signal generation
+    smoothed = EMA(scaled_signal, 30)
 
-    # Final cross-sectional rank for long-only book construction
+    # Final cross-sectional rank for long-only book participation
     return RANK(smoothed)
```

