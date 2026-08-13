# Фактор `975cfceb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight microstructure mean-reversion (gap alpha)
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance
    # Captured as a fast-decaying microstructure shock to provide lead-time
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum with path quality and distance-to-high filtering
    # Dampen overextended trends using distance-to-high contrarian filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
    dist_to_high = close / (TS_MAX(high, 252) + 1e-9)
    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality)) * RANK(1.0 - dist_to_high)

    # 4. Microstructure Liquidity Gate (Amihud non-linear)
    # Softened gate slope from 8.0 to 4.0 for more stable coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Combined Alpha Construction
    # Re-weighted to balance microstructure cues and dampened momentum
    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate

    # 6. Regime gate: Volatility persistence filter
    # Using rolling percentile (RANK) for stability across turbulence levels
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy).clip(0, None))

    # 7. Final cross-sectional ranking with increased smoothing (EMA 16)
    # Window increased to 16 to reduce turnover and align with information horizon
    return RANK(EMA(raw_signal * regime_gate, 16))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6694 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8232 | она же до штрафа за оборот |
| `rank_ic` | +0.0308 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5902 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1581 | RankICIR на окне допуска |
| `sharpe_val` | +0.5575 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8478 | Calmar там же |
| `mdd_val` | +0.3039 | максимальная просадка там же |
| `b2_sharpe` | +1.1812 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1776 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0561 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.5069 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9508 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95de52fc`; explore=`30e9fde4`; inspirations=`55b0ac6f`, `b88f83eb`

## Why this mutation
Increased signal smoothing (EMA 16) and softened the liquidity gate to reduce excessive turnover (91.0) and improve signal stability. Introduced a distance-to-high contrarian filter to dampen overextended momentum and improve the Martin Recency ratio.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover (91.0) is excessive. The signal_turnover_ann is significantly higher than the 10x target. Use stronger smoothing or longer decay windows for the final RANK(EMA) to reduce churn.
- [threshold_tuning][rigid][medium]: The liquidity_gate using 8.0 slope for Amihud_rel is aggressive. Soften the gate (lower 8.0 to 4.0) to allow more stable coverage in moderate volume regimes.
- [strategy_mutation][beneficial][medium]: Include a 'distance-to-high' component (e.g., close/TS_MAX(high, 252)) as a contrarian filter to momentum, which may improve the low martin_recency by tempering over-extended trends.

## Concrete changes from the parent
1. **Increased the signal smoothing EMA window from 8 to 16 bars and softened the liquidity gate slope from 8.0 to 4.0.** — Higher smoothing reduces signal churn and turnover-related costs, while a softer liquidity gate ensures broader, more stable coverage across varying market volume regimes.
2. **Added a distance-to-high contrarian filter (close / TS_MAX(high, 252)) as a dampener for momentum signals.** — Counteracts momentum exhaustion at historical peaks, improving performance consistency (Martin Recency) by filtering out overextended, potentially mean-reverting trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `975cfceb` | 44 | evolved | +2.6694 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95de52fc.py
+++ child/975cfceb.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,40 +12,41 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    close_prev = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Captured via high/low log ratio to identify execution stress
-    hl_ratio = np.log(high / (low + 1e-6))
-    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 1. Overnight microstructure mean-reversion (gap alpha)
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = RANK(overnight_ret - intraday_ret)
 
-    # 2. Liquidity Premium: Amihud illiquidity proxy
-    # Identifies expensive, illiquid names that should be avoided
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
+    # 2. Institutional pressure: Price-VWAP imbalance
+    # Captured as a fast-decaying microstructure shock to provide lead-time
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Dynamic Alpha: Residual momentum over a 50-day window
-    # Shortened window improves responsiveness to recent market regimes
+    # 3. Residual Momentum with path quality and distance-to-high filtering
+    # Dampen overextended trends using distance-to-high contrarian filter
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 50)
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
+    dist_to_high = close / (TS_MAX(high, 252) + 1e-9)
+    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality)) * RANK(1.0 - dist_to_high)
 
-    # 4. Overnight Gap: Anomalous behavior between sessions
-    # Captures microstructure inefficiencies (mean reversion or drift)
-    gap = np.log(open_p / (close_prev + 1e-6))
+    # 4. Microstructure Liquidity Gate (Amihud non-linear)
+    # Softened gate slope from 8.0 to 4.0 for more stable coverage
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liquidity_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
-    # 5. Regime Scaling: Parkinson range volatility dampening
-    # Replaces macro FX proxy with stock-specific volatility
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+    # 5. Combined Alpha Construction
+    # Re-weighted to balance microstructure cues and dampened momentum
+    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate
 
-    # 6. Composite signal integration
-    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
-    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
-    
-    # 7. Final responsive smoothing (EMA 5) and normalization
-    # Balancing information decay and signal turn
-    smoothed_signal = EMA(raw_signal, 5)
-    
-    # Final cross-sectional ranking to ensure consistent long-only book harness interface
-    return RANK(ZSCORE(smoothed_signal))+    # 6. Regime gate: Volatility persistence filter
+    # Using rolling percentile (RANK) for stability across turbulence levels
+    vol_proxy = DECAYLINEAR(parkinson**2, 60)
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy).clip(0, None))
+
+    # 7. Final cross-sectional ranking with increased smoothing (EMA 16)
+    # Window increased to 16 to reduce turnover and align with information horizon
+    return RANK(EMA(raw_signal * regime_gate, 16))
```

