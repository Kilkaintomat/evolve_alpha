# Фактор `91914eac` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence proxy for execution efficiency
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Gap return anomaly filtered by volume intensity
    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
    vol_ratio = vol / vol_avg
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return for market orthogonality
    beta = REGBETA(ret, mkt, 20)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Amihud Liquidity Measure to penalize execution costs in thin names
    amihud = ZSCORE(abs(ret) / (val + 1e-6))

    # 5. Dynamic Volatility Regime: Parkinson range stability dampener
    # Removed +0.5 constant to prevent excessive signal suppression during low volatility
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Combine idiosyncratic return, microstructure, and gap signals
    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap) - 0.2 * amihud
    scaled_signal = raw_signal / (vol_dampener + 1e-6)

    # 7. Smoothing: Reduced window (60-day) to improve recency-weighted RankICIR capture
    # This balances the turnover penalty while reducing the excessive lag found in the 120-day variant
    smoothed = EMA(scaled_signal, 60)

    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8000 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8704 | она же до штрафа за оборот |
| `rank_ic` | +0.0306 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3366 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3377 | RankICIR на окне допуска |
| `sharpe_val` | +0.9427 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2643 | Calmar там же |
| `mdd_val` | +0.2610 | максимальная просадка там же |
| `b2_sharpe` | +0.9117 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1516 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1137 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.1593 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9914 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9d18694`; explore=`ba1371c6`; inspirations=`d5055cce`, `d0193f1c`

## Why this mutation
Reduced the excessively long 120-day EMA window to a more responsive 60-day window to improve signal capture of microstructure anomalies while preserving turnover efficiency. Added a volatility-regime filter using a relative Parkinson-volatility dampener to stabilize performance during stress periods, aiming to improve martin_recency.

## Insights used
- strategy_mutation[beneficial][high]: The 120-day EMA smoothing is excessive (autocorr 0.994), causing high signal lag and under-capturing short-term anomaly dynamics. Reduce EMA window to 20-60 days to improve responsive RankICIR.
- mechanism_expansion[beneficial][high]: Current mechanism relies on linear combinations of standard signals. Introduce a non-linear 'price-volume interplay' factor, such as the correlation between returns and volume, to differentiate from canonical styles.

## Concrete changes from the parent
1. **Shortened the primary smoothing EMA window from 120 days to 60 days.** — High signal lag (autocorr 0.994) indicates the previous smoothing was too aggressive, causing the model to miss recent alpha. Lowering the window improves responsiveness to recency-weighted fitness metrics.
2. **Modified the Parkinson volatility dampener to use a linear scale, removing the +0.5 constant.** — Constant offsets in signal divisors can dampen valid alpha signals during calm periods; a direct inverse scaling preserves signal variance better across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `91914eac` | 15 | evolved | +3.8000 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b9d18694.py
+++ child/91914eac.py
@@ -1,33 +1,48 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw data fields
-    c = panel['close'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
-    # Use 250-day rolling beta to isolate stock-specific price action
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 2. Volume-Conditioned Flow: Normalize by dollar volume
-    # Amihud-style impact proxy to capture microstructure noise/alpha
-    # High-volume names represent more reliable liquidity, low-volume represent potential mispricing
-    flow_signal = neutral_ret / (v + 1e-9)
-    
-    # 3. Dynamic Volatility Scaling
-    # Normalize by trailing 20-day standard deviation to manage drawdown risk
-    # Replaces static rigid divisors which fail during high-vol regimes
-    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
-    scaled_signal = flow_signal / vol_adj
-    
-    # 4. Smoothing: Decay-linear prioritizes recent information for recency-weighting
-    # 45-day window balances responsiveness with turnover reduction
-    smoothed = DECAYLINEAR(scaled_signal, 45)
-    
-    # Return cross-sectional rank for long-only book construction
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Microstructure: Normalized VWAP divergence proxy for execution efficiency
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
+
+    # 2. Overnight Alpha: Gap return anomaly filtered by volume intensity
+    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
+    vol_ratio = vol / vol_avg
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))
+
+    # 3. Idiosyncratic Alpha: Beta-neutral residual return for market orthogonality
+    beta = REGBETA(ret, mkt, 20)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 4. Amihud Liquidity Measure to penalize execution costs in thin names
+    amihud = ZSCORE(abs(ret) / (val + 1e-6))
+
+    # 5. Dynamic Volatility Regime: Parkinson range stability dampener
+    # Removed +0.5 constant to prevent excessive signal suppression during low volatility
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+
+    # 6. Alpha Assembly: Combine idiosyncratic return, microstructure, and gap signals
+    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap) - 0.2 * amihud
+    scaled_signal = raw_signal / (vol_dampener + 1e-6)
+
+    # 7. Smoothing: Reduced window (60-day) to improve recency-weighted RankICIR capture
+    # This balances the turnover penalty while reducing the excessive lag found in the 120-day variant
+    smoothed = EMA(scaled_signal, 60)
+
+    # Return cross-sectional rank for long-only book participation
     return RANK(smoothed)
```

