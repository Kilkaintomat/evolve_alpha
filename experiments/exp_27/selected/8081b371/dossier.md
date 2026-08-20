# Фактор `8081b371` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Structural Component: 252-day residual momentum
    # Isolates idiosyncratic price drift from market-wide trends
    beta = REGBETA(ret, mkt, 250)
    resid = ret - (beta.shift(1) * mkt)
    mom = resid.rolling(252).sum()

    # 2. Microstructure Component: 10-day price pressure normalized by Parkinson volatility
    # Captures short-term price discovery pressure robust to volatility-denominated outliers
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson.rolling(10).mean().pow(0.5) + 1e-6
    price_pressure = (ret / vol_adj).rolling(10).sum()

    # 3. Composite Signal: Rank-sum of structural and microstructure components
    # Summing ranks prevents one feature from dominating and ensures a uniform signal distribution
    raw_signal = RANK(mom) + RANK(price_pressure)

    # 4. Temporal Smoothing: Apply 60-day DECAYLINEAR to enforce persistence
    # Reduces high-frequency signal churn and lowers turnover-related costs
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking ensures stable inputs for the B2 projection engine
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4612 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4823 | она же до штрафа за оборот |
| `rank_ic` | +0.0282 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0717 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2286 | RankICIR на окне допуска |
| `sharpe_val` | +0.0519 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4647 | Calmar там же |
| `mdd_val` | +0.2854 | максимальная просадка там же |
| `b2_sharpe` | +2.6042 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4433 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0803 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.4255 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8493 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e79945e3`; explore=`a2cefa3c`; inspirations=`d7fb19ef`, `08c06cd6`

## Why this mutation
The current signal suffers from excessive turnover and a short information horizon. I am replacing the noisy gap * flow interaction with a dual-layer signal combining a 252-day idiosyncratic momentum (long-term structural) and a 10-day Parkinson-Range normalized price pressure (short-term microstructure), using a robust Rank-based combination that is less sensitive to outliers.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short.
- [turnover_regularization][beneficial][high]: Signal turnover (29.7) is excessive, triggering a 0.074 penalty.
- [policy_bias][harmful][high]: RankIC (-0.0046) is slightly negative, indicating the current logic is effectively counter-trend or mismatched.

## Concrete changes from the parent
1. **Implemented a dual-horizon signal structure: 252-bar residual momentum for structural persistence and 10-bar volatility-normalized price pressure for microstructure efficiency.** — Combining these horizons balances the signal lifespan; the long-term component provides the 'why' (structural trend) while the short-term component provides the 'when' (entry timing), reducing reliance on noisy daily-gap signals.
2. **Replaced arithmetic interaction with a sum of cross-sectional ranks.** — Arithmetic interactions between features often lead to extreme value suppression. Summing ranks ensures that both the momentum and microstructure components contribute equally to the final signal, stabilizing the cross-sectional distribution and improving RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8081b371` | 17 | evolved | +0.4612 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e79945e3` | 16 | evolved | +2.6183 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b0fa8e9e` | 1 | seed | -2.3346 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e79945e3.py
+++ child/8081b371.py
@@ -1,38 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR, RANK
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for signal construction
-    close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unpack necessary primitives for signal construction
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Institutional Flow: Return-Volume correlation captures participation bias
-    # Using 30-day window to identify institutional persistence
-    flow = CORR(ret, vol, 30)
+    # 1. Structural Component: 252-day residual momentum
+    # Isolates idiosyncratic price drift from market-wide trends
+    beta = REGBETA(ret, mkt, 250)
+    resid = ret - (beta.shift(1) * mkt)
+    mom = resid.rolling(252).sum()
 
-    # 2. Parkinson Volatility: Robust microstructure noise measurement
-    # Scaling the signal by vol prevents high-vol outliers from dominating the B2 book
-    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6
+    # 2. Microstructure Component: 10-day price pressure normalized by Parkinson volatility
+    # Captures short-term price discovery pressure robust to volatility-denominated outliers
+    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_adj = parkinson.rolling(10).mean().pow(0.5) + 1e-6
+    price_pressure = (ret / vol_adj).rolling(10).sum()
 
-    # 3. Abnormal Volume: Identify liquidity-driven anomalies
-    # Cross-sectional rank ensures we catch relative volume spikes
-    vol_ma = TS_MEAN(vol, 40)
-    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
+    # 3. Composite Signal: Rank-sum of structural and microstructure components
+    # Summing ranks prevents one feature from dominating and ensures a uniform signal distribution
+    raw_signal = RANK(mom) + RANK(price_pressure)
 
-    # 4. Composite signal generation
-    # Interaction of flow, liquidity and volatility normalization
-    raw_signal = (flow * abnormal_vol) / vol_adj
+    # 4. Temporal Smoothing: Apply 60-day DECAYLINEAR to enforce persistence
+    # Reduces high-frequency signal churn and lowers turnover-related costs
+    smoothed = DECAYLINEAR(raw_signal, 60)
 
-    # 5. Temporal Decay: Extended to 90 bars to optimize turnover
-    # Reduces high-churn components and suppresses noise
-    smoothed = DECAYLINEAR(raw_signal, 90)
-
-    # 6. Final cross-sectional ranking provides a stable input for the B2 book
-    # Normalizing with ZSCORE(RANK) ensures the factor is standard normal
-    return ZSCORE(RANK(smoothed))+    # Final cross-sectional ranking ensures stable inputs for the B2 projection engine
+    return RANK(smoothed)
```

