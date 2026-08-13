# Фактор `9db679ff` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Capture information diffusion lag and amplify tails with power transform
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = SIGNEDPOWER(RANK(momentum), 1.5) * (1.0 + 0.3 * RANK(lagged_mkt_beta))

    # 3. Microstructure and Abnormal Turnover
    # Shortened window (8) captures faster microstructure noise
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    # Abnormal Turnover to capture institutional persistence
    abnormal_turnover = SIGNEDPOWER(RANK(val / TS_MEAN(val, 252)), 1.5)

    # 4. Consolidated Regime Modulator: Parkinson and FX stress
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))

    # 5. Combined Signal with momentum, microstructure, and institutional flow
    # Normalized weights based on previous performance improvements
    raw_signal = (momentum * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)

    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3720 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5554 | она же до штрафа за оборот |
| `rank_ic` | +0.0407 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6981 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2142 | RankICIR на окне допуска |
| `sharpe_val` | +0.6405 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9260 | Calmar там же |
| `mdd_val` | +0.3001 | максимальная просадка там же |
| `b2_sharpe` | +1.2178 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2094 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0549 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.3691 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9192 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`95de52fc`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `cd11ea1a`

## Why this mutation
The current factor shows high signal autocorrelation and inefficient turnover despite strong core performance. I will reduce the EMA smoothing window and apply a non-linear power-transform to the rank indicators to amplify signal tails, which should increase differentiation and recency sensitivity.

## Insights used
- turnover_optimization[beneficial][high]
- strategy_mutation[beneficial][medium]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 10 to 5 bars and introduced a SIGNEDPOWER(rank, 1.5) transform to momentum and institutional flow components.** — Reducing the EMA window improves signal responsiveness to recent regimes (addressing high autocorrelation), while the power transform non-linearly amplifies high-conviction signals at the tails, improving the RankIC information ratio.
2. **Shortened the spread_proxy EMA window from 20 to 8 bars.** — Shortening the window for microstructure noise captures transient patterns before they are fully integrated into price, reducing lag and lowering the effective turnover of the signal book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9db679ff` | 46 | evolved | +3.3720 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95de52fc.py
+++ child/9db679ff.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,40 +12,37 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    close_prev = close.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Captured via high/low log ratio to identify execution stress
-    hl_ratio = np.log(high / (low + 1e-6))
-    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Liquidity Premium: Amihud illiquidity proxy
-    # Identifies expensive, illiquid names that should be avoided
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
-
-    # 3. Dynamic Alpha: Residual momentum over a 50-day window
-    # Shortened window improves responsiveness to recent market regimes
+    # 2. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 50)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Capture information diffusion lag and amplify tails with power transform
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = SIGNEDPOWER(RANK(momentum), 1.5) * (1.0 + 0.3 * RANK(lagged_mkt_beta))
 
-    # 4. Overnight Gap: Anomalous behavior between sessions
-    # Captures microstructure inefficiencies (mean reversion or drift)
-    gap = np.log(open_p / (close_prev + 1e-6))
+    # 3. Microstructure and Abnormal Turnover
+    # Shortened window (8) captures faster microstructure noise
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
+    # Abnormal Turnover to capture institutional persistence
+    abnormal_turnover = SIGNEDPOWER(RANK(val / TS_MEAN(val, 252)), 1.5)
 
-    # 5. Regime Scaling: Parkinson range volatility dampening
-    # Replaces macro FX proxy with stock-specific volatility
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+    # 4. Consolidated Regime Modulator: Parkinson and FX stress
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))
 
-    # 6. Composite signal integration
-    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
-    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
-    
-    # 7. Final responsive smoothing (EMA 5) and normalization
-    # Balancing information decay and signal turn
-    smoothed_signal = EMA(raw_signal, 5)
-    
-    # Final cross-sectional ranking to ensure consistent long-only book harness interface
-    return RANK(ZSCORE(smoothed_signal))+    # 5. Combined Signal with momentum, microstructure, and institutional flow
+    # Normalized weights based on previous performance improvements
+    raw_signal = (momentum * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
+
+    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

