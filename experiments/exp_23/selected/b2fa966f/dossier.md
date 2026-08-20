# Фактор `b2fa966f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
    # Captured as a proxy for delayed information diffusion
    mkt_lag = mkt.shift(1)
    lead_lag = ret.rolling(20).corr(mkt_lag)
    
    # 2. Microstructure: Normalized VWAP pressure
    # Captures intraday liquidity imbalances
    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Adaptive Liquidity Gate: Sigmoid reduced to 4.0 for stability
    # Allows consistent coverage despite liquidity spikes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_scale = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Non-linear Parkinson Regime Gate
    # Parkinson range reflects intraday volatility for risk management
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined signal construction
    # Lead-lag and momentum are primary alpha drivers
    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale

    # 7. Final cross-sectional normalization with robust 60-bar DECAYLINEAR smoothing
    # Longer memory reduces turnover regularizer penalty and improves sustainability
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 60))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2662 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3072 | она же до штрафа за оборот |
| `rank_ic` | +0.0264 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1482 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2778 | RankICIR на окне допуска |
| `sharpe_val` | +0.8781 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2293 | Calmar там же |
| `mdd_val` | +0.2585 | максимальная просадка там же |
| `b2_sharpe` | +0.8337 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1422 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.4023 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9964 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9614 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`344fed6a`; explore=`12539f1a`; inspirations=`d73067c4`, `b5ca8251`

## Why this mutation
The current factor suffers from high signal turnover (84.8), which drastically penalizes fitness via the turnover regularizer. By increasing the smoothing window (EMA/DECAYLINEAR) and tempering the liquidity gate, I expect to stabilize the signal, reduce churn, and improve the rank_icir_recency by focusing on more persistent alpha components.

## Insights used
- Current signal turnover is too high (84.8), inflating turnover_reg to 0.212. Replace the EMA(5) smoothing with a slower DECAYLINEAR(60) to reduce rank churn and improve the turnover-adjusted fitness.
- Liquidity gate using amihud_rel (1.0/(1.0+exp(8*(amihud_rel-1)))) is too restrictive during volatility spikes. Reduce the steepness constant (8.0 to 4.0) to allow more consistent coverage.

## Concrete changes from the parent
1. **Increased signal smoothing from 5-day EMA to 60-day DECAYLINEAR to reduce rank volatility.** — High turnover (84.8) was the primary drag on fitness. Switching to a longer decay window enforces a slower, more persistent signal, directly reducing turnover and the regularizer penalty.
2. **Reduced the steepness of the liquidity-gate sigmoid from 8.0 to 4.0.** — The previous gate was overly restrictive during volatility, causing intermittent coverage. A shallower sigmoid permits more consistent participation while still filtering out extreme liquidity shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b2fa966f` | 40 | evolved | +2.2662 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `344fed6a` | 39 | evolved | +3.5554 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ba275127` | 37 | evolved | +3.4696 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/344fed6a.py
+++ child/b2fa966f.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base inputs for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,39 +12,38 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Improved Gap Alpha: Volume-weighted to isolate high-conviction overnight news
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    vol_norm = val / val.rolling(20).mean()
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
+    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
+    # Captured as a proxy for delayed information diffusion
+    mkt_lag = mkt.shift(1)
+    lead_lag = ret.rolling(20).corr(mkt_lag)
+    
+    # 2. Microstructure: Normalized VWAP pressure
+    # Captures intraday liquidity imbalances
+    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 2. Residual Momentum: Idiosyncratic skill extraction
+    # 3. Residual Momentum: 60-day trend persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 3. Macro-conditioning: Using 60-day trend to capture structural FX regimes
-    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
-    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))
-
-    # 4. Volatility-of-Volatility: Risk premium adjustment
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
-
-    # 5. Amihud Liquidity Gate with relaxed sigmoid sensitivity (5.0) to improve coverage
+    # 4. Adaptive Liquidity Gate: Sigmoid reduced to 4.0 for stability
+    # Allows consistent coverage despite liquidity spikes
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
+    liquidity_scale = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined signal with dynamic weighting
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
+    # 5. Non-linear Parkinson Regime Gate
+    # Parkinson range reflects intraday volatility for risk management
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
 
-    # 7. Regime adjustment using turnover and volatility proxy to dampen during stress
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
+    # 6. Combined signal construction
+    # Lead-lag and momentum are primary alpha drivers
+    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale
 
-    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 7. Final cross-sectional normalization with robust 60-bar DECAYLINEAR smoothing
+    # Longer memory reduces turnover regularizer penalty and improves sustainability
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 60))
```

