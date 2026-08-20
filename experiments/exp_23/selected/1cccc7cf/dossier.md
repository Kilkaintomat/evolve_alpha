# Фактор `1cccc7cf` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap, scaled cross-sectionally
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Relative Volume Shock vs Price-VWAP imbalance
    # Use relative volume (current/median-20) to capture localized liquidity shocks
    rel_val = val / (val.rolling(20).median() + 1e-6)
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_val)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator (RANKed to normalize impacts)
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalty
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est

    # 7. Regime gating: Parkinson proxy with logistic damping to prevent abrupt signal drops
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Logistic damping (sigmoid) provides a smooth, non-discontinuous penalty for high volatility
    regime_gate = 1.0 / (1.0 + np.exp(3.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 8. Final scaling: 5-bar EMA for reactivity, result is RANK-normalized to stabilize turnover
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8914 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1772 | она же до штрафа за оборот |
| `rank_ic` | +0.0344 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5644 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0020 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2124 | RankICIR на окне допуска |
| `sharpe_val` | +1.1718 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4035 | Calmar там же |
| `mdd_val` | +0.2937 | максимальная просадка там же |
| `b2_sharpe` | +2.5315 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3745 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0631 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +114.3183 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8227 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9ac28948`; explore=`b4064f4c`; inspirations=`cdfeadf9`, `19f9d0d6`

## Why this mutation
This mutation preserves the high-performing momentum and microstructure core while introducing a relative-volume shock mechanism to replace raw volume pressure, directly addressing the beneficial insight regarding institutional flow. We additionally replace the restrictive Parkinson regime gate with a more linear damping mechanism to improve martin_recency, ensuring the signal remains robust across varying volatility regimes without inducing excessive turnover.

## Insights used
- [strategy_mutation][beneficial][medium]: The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.
- [threshold_tuning][fragile][medium]: Parkinson volatility regime_gate (step 7) uses a hard ZSCORE(vol_proxy).clip(0, None). Since martin_recency is -3.15, consider non-linear decay or thresholding to better filter high-vol regimes that induce drawdowns.

## Concrete changes from the parent
1. **Replaced raw volume ranking with a relative volume shock (current value / 20-bar rolling median) to target institutional flow.** — Raw volume is often dominated by structural size differences between assets; relative volume shocks better isolate temporary institutional liquidity shifts, improving the signal's information content.
2. **Replaced the hard ZSCORE clip with a continuous logistic damping function for volatility regimes.** — Hard thresholds induce discontinuous jumps in factor signals; a sigmoid damping function provides smoother transition during high volatility, protecting against tail-induced drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1cccc7cf` | 42 | evolved | +2.8914 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9ac28948` | 33 | evolved | +2.7261 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9ac28948.py
+++ child/1cccc7cf.py
@@ -15,39 +15,39 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Component Alpha: Overnight vs Intraday Gap
+    # 1. Component Alpha: Overnight vs Intraday Gap, scaled cross-sectionally
     overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Institutional pressure: Price-VWAP imbalance
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 2. Institutional pressure: Relative Volume Shock vs Price-VWAP imbalance
+    # Use relative volume (current/median-20) to capture localized liquidity shocks
+    rel_val = val / (val.rolling(20).median() + 1e-6)
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_val)
 
     # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
-    # Captures liquidity friction to dampen names with excessive spreads
+    # 4. Microstructure: Corwin-Schultz spread estimator (RANKed to normalize impacts)
     hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
-    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
 
     # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean()
-    # Using sigmoid for smooth decay instead of binary threshold to reduce signal noise
     liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
     conditioned_momentum = RANK(momentum) * liquidity_gate
 
     # 6. Combined signal construction with liquidity/spread penalty
-    # Incorporate spread_est as a penalty to favor names with lower execution costs
-    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * RANK(gap_alpha) - 0.1 * RANK(spread_est)
+    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est
 
-    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    # 7. Regime gating: Parkinson proxy with logistic damping to prevent abrupt signal drops
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # Logistic damping (sigmoid) provides a smooth, non-discontinuous penalty for high volatility
+    regime_gate = 1.0 / (1.0 + np.exp(3.0 * (ZSCORE(vol_proxy) - 0.5)))
 
-    # 8. Final scaling: Shortened EMA (from 10 to 5) for higher reactivity and RANK to stabilize turnover
+    # 8. Final scaling: 5-bar EMA for reactivity, result is RANK-normalized to stabilize turnover
     return RANK(EMA(raw_signal * regime_gate, 5))
```

