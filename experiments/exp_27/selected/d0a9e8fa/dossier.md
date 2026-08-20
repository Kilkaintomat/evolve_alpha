# Фактор `d0a9e8fa` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Overnight and Intraday decomposition
    # Capturing separate regimes to improve information efficiency
    overnight_gap = (o / c_prev) - 1
    intraday_drift = (c / o) - 1
    
    # 2. Idiosyncratic Residual Trend
    # Estimate beta-neutral drift using 60-bar OLS window
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum()
    
    # 3. Liquidity-drift with non-linear sensitivity
    # Applying SIGNEDPOWER to accentuate significant idiosyncratic moves
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    liquidity_drift = SIGNEDPOWER(RANK(drift), 2.0) * RANK(vol_ratio)

    # 4. Volatility Scaling
    # Relative Parkinson range to identify exhaustion regimes
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 5. Composite signal construction
    # Balanced interaction of overnight dynamics and idiosyncratic drift
    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift) + liquidity_drift) / (vol_adj + 1e-6)

    # 6. Temporal smoothing: 40-day decay to reduce turnover
    # Increased window to align with lower decay horizon and reduce costs
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0404 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1115 | она же до штрафа за оборот |
| `rank_ic` | +0.0202 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7766 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1239 | RankICIR на окне допуска |
| `sharpe_val` | +0.9208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3385 | Calmar там же |
| `mdd_val` | +0.2746 | максимальная просадка там же |
| `b2_sharpe` | +1.8718 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3472 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0957 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.4444 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9883 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9775 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6bc9d324`; explore=`86a39344`; inspirations=`2688ab59`, `b31f4a38`

## Why this mutation
The current factor suffers from high turnover and style crowding due to linear drift components. I am introducing a non-linear microstructure component using overnight vs intraday return decomposition and a SIGNEDPOWER transformation to heighten sensitivity to idiosyncratic residual trends, aimed at improving tail performance for the beta-neutral book.

## Insights used
- [new_mechanism][beneficial][high]
- [threshold_tuning][fragile][low]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Decomposed returns into overnight (open/prev_close) and intraday (close/open) components to capture distinct information regimes.** — Separating overnight gap behavior from intraday drift provides more granular signal components, reducing noise present in simple close-to-close returns.
2. **Applied a non-linear SIGNEDPOWER transformation (power=2.0) to the liquidity-drift component.** — Non-linear scaling emphasizes extreme residual moves, helping the ranking distinguish between noise and significant idiosyncratic momentum.
3. **Increased the DECAYLINEAR smoothing window to 40 bars.** — Extending the window reduces signal churn and turnover, lowering the turnover regularizer penalty and improving overall Martin ratio stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d0a9e8fa` | 21 | evolved | +1.0404 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6bc9d324` | 20 | evolved | -0.6345 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6bc9d324.py
+++ child/d0a9e8fa.py
@@ -1,49 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_RANK
+from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    c_prev = close.shift(1)
+    mkt = panel['mkt_ret'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Institutional Flow Proxy: Return-Volume correlation
-    # Captured via 30-day window to identify persistent flow-driven trends
-    flow = RANK(CORR(ret, val, 30))
+    # 1. Overnight and Intraday decomposition
+    # Capturing separate regimes to improve information efficiency
+    overnight_gap = (o / c_prev) - 1
+    intraday_drift = (c / o) - 1
+    
+    # 2. Idiosyncratic Residual Trend
+    # Estimate beta-neutral drift using 60-bar OLS window
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta.shift(1) * mkt)
+    drift = resid.rolling(20).sum()
+    
+    # 3. Liquidity-drift with non-linear sensitivity
+    # Applying SIGNEDPOWER to accentuate significant idiosyncratic moves
+    med_vol = vol.rolling(60).median()
+    vol_ratio = vol / (med_vol + 1e-9)
+    liquidity_drift = SIGNEDPOWER(RANK(drift), 2.0) * RANK(vol_ratio)
 
-    # 2. Refined Overnight Gap + Intraday Mean Reversion
-    # Combining gap with short-term return reversal to capture intraday dynamics
-    overnight_gap = RANK(open_p / c_prev - 1)
-    mean_reversion = -1 * TS_RANK(ret, 5)
-    gap_component = overnight_gap + mean_reversion
+    # 4. Volatility Scaling
+    # Relative Parkinson range to identify exhaustion regimes
+    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
+    vol_adj = vol_norm.pow(0.5)
 
-    # 3. Microstructure: Parkinson-style volatility normalized by a 60-bar trend
-    def get_parkinson(h, l, window):
-        # Parkinson range to proxy exhaustion
-        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
-        
-    vol_short = get_parkinson(high, low, 5)
-    vol_long = get_parkinson(high, low, 60)
-    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))
+    # 5. Composite signal construction
+    # Balanced interaction of overnight dynamics and idiosyncratic drift
+    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift) + liquidity_drift) / (vol_adj + 1e-6)
 
-    # 4. Liquidity-Gating: Refined Amihud ratio
-    # Captures true price impact; lower liquidity dampens signal noise
-    amihud = RANK((ret.abs() / (val + 1e-6)).rolling(60).mean())
-    liquidity_gate = 1.0 - amihud
+    # 6. Temporal smoothing: 40-day decay to reduce turnover
+    # Increased window to align with lower decay horizon and reduce costs
+    smoothed = DECAYLINEAR(raw_signal, 40)
 
-    # 5. Composite signal: Combine flow, gap/reversion, and exhaustion
-    # Multiplied by liquidity_gate to ensure signal is strong only in liquid environments
-    raw_signal = (flow + gap_component - micro_exhaust) * liquidity_gate
-
-    # 6. Temporal Decay: 15-bar decay for increased responsiveness
-    # Reduced window addresses excessive lag and improves rank IC decay horizon
-    smoothed = DECAYLINEAR(raw_signal, 15)
-
-    # Final ranking for optimal cross-sectional projection
+    # Final cross-sectional ranking
     return RANK(smoothed)
```

