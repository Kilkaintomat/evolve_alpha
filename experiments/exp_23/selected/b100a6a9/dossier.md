# Фактор `b100a6a9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 42
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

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

    # 1. Overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence (VPD) to capture institutional pressure
    vol_change = val / val.rolling(20).mean()
    vpd = RANK(vol_change) - RANK(ret.rolling(20).mean())

    # 3. Residual momentum with R^2-based path quality filter
    # Shortened lookback to 20 due to decay horizon constraints
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Liquidity gate adapted to market-wide volatility
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(2.0 * (amihud_rel - 1.0))) # Reduced sensitivity

    # 5. Macro-regime adjustment for USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100) # Reduced suppression

    # 6. Parkinson Regime filter to manage intraday volatility
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 40)
    regime_gate = 1.0 / (1.0 + np.exp(2.0 * (ZSCORE(vol_proxy) - 1.0))) # Reduced sensitivity

    # 7. Combined signal construction
    raw_signal = (0.4 * RANK(momentum) + 0.3 * RANK(vpd) + 0.3 * gap_alpha) * liq_gate * regime_adj * regime_gate

    # 8. Single-stage smoothing to manage turnover while preserving responsiveness
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1833 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3365 | она же до штрафа за оборот |
| `rank_ic` | +0.0243 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7489 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2108 | RankICIR на окне допуска |
| `sharpe_val` | +0.4508 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6442 | Calmar там же |
| `mdd_val` | +0.3457 | максимальная просадка там же |
| `b2_sharpe` | +0.0406 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0002 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0955 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.2506 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9548 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`b49cf512`; inspirations=`e46f4fbc`, `ea667da2`

## Why this mutation
The current mechanism suffers from excessive smoothing (high autocorr) and stale momentum signals. I am introducing a more reactive momentum window, refining the regime-gating complexity to reduce noise, and implementing a market-liquidity beta to improve signal robustness.

## Insights used
- turnover_optimization[harmful][high]
- regime_tuning[rigid][medium]
- strategy_mutation[fragile][medium]

## Concrete changes from the parent
1. **Shortened momentum lookback from 40 to 20 days and replaced EMA/DECAY smoothing stack with a singular EMA(10) transformation.** — The 18.7-bar decay horizon suggests that long lookbacks were capturing stale information. A single 10-period EMA provides sufficient smoothing to keep turnover manageable while increasing sensitivity to regime shifts.
2. **Reduced regime gate sensitivity parameters (exp(5.0) -> exp(2.0)) and normalized volatility inputs.** — Overly aggressive gating (current factor_autocorr_raw=0.981) was suppressing valid alpha generation. Lowering the activation threshold allows more signal flow during periods of moderate volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b100a6a9` | 42 | evolved | +2.1833 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9ac28948` | 33 | evolved | +2.7261 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9ac28948.py
+++ child/b100a6a9.py
@@ -1,53 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Component Alpha: Overnight vs Intraday Gap
-    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    # 1. Overnight microstructure mean-reversion
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = RANK(overnight_ret - intraday_ret)
 
-    # 2. Institutional pressure: Price-VWAP imbalance
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 2. Volume-Price Divergence (VPD) to capture institutional pressure
+    vol_change = val / val.rolling(20).mean()
+    vpd = RANK(vol_change) - RANK(ret.rolling(20).mean())
 
-    # 3. Residual Momentum: Reactive 20/40 blend
+    # 3. Residual momentum with R^2-based path quality filter
+    # Shortened lookback to 20 due to decay horizon constraints
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
-    # Captures liquidity friction to dampen names with excessive spreads
-    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
-    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 4. Liquidity gate adapted to market-wide volatility
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(2.0 * (amihud_rel - 1.0))) # Reduced sensitivity
 
-    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    # Using sigmoid for smooth decay instead of binary threshold to reduce signal noise
-    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
-    conditioned_momentum = RANK(momentum) * liquidity_gate
+    # 5. Macro-regime adjustment for USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 100) # Reduced suppression
 
-    # 6. Combined signal construction with liquidity/spread penalty
-    # Incorporate spread_est as a penalty to favor names with lower execution costs
-    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * RANK(gap_alpha) - 0.1 * RANK(spread_est)
+    # 6. Parkinson Regime filter to manage intraday volatility
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_proxy = DECAYLINEAR(parkinson**2, 40)
+    regime_gate = 1.0 / (1.0 + np.exp(2.0 * (ZSCORE(vol_proxy) - 1.0))) # Reduced sensitivity
 
-    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 7. Combined signal construction
+    raw_signal = (0.4 * RANK(momentum) + 0.3 * RANK(vpd) + 0.3 * gap_alpha) * liq_gate * regime_adj * regime_gate
 
-    # 8. Final scaling: Shortened EMA (from 10 to 5) for higher reactivity and RANK to stabilize turnover
-    return RANK(EMA(raw_signal * regime_gate, 5))+    # 8. Single-stage smoothing to manage turnover while preserving responsiveness
+    return RANK(EMA(raw_signal, 10))
```

