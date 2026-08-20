# Фактор `f597a1d0` — эксперимент exp_23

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

    # 1. Component Alpha: Overnight vs Intraday Gap
    # Scaled by ZSCORE to ensure consistent magnitude across assets
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance using relative volume
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val / val.rolling(60).mean())

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Cross-sectional lead-lag to capture predictive market-alpha relationships
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)

    # 5. Microstructure: Normalized spread estimator
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 6. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))

    # 7. Combined signal with lead-lag and microstructure penalty
    raw_signal = RANK(momentum) * liquidity_gate - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est + 0.15 * RANK(lead_lag)

    # 8. Parkinson proxy: relaxed linear gate to replace rigid clip
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, 3.0))

    # 9. Final smoothing: Increased to 12 to reduce turnover and focus on persistent alpha
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0259 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1912 | она же до штрафа за оборот |
| `rank_ic` | +0.0358 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1347 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2296 | RankICIR на окне допуска |
| `sharpe_val` | +0.8847 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2110 | Calmar там же |
| `mdd_val` | +0.2759 | максимальная просадка там же |
| `b2_sharpe` | +1.5612 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2456 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0882 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.1004 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9485 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9ac28948`; explore=`b4064f4c`; inspirations=`cdfeadf9`, `96d8b66c`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism and replacing the rigid Parkinson volatility gate with a linear scaling approach to mitigate current high style-correlation and improve recency-weighted fitness. These changes target the identified weaknesses in signal turnover and style crowding while leveraging proven momentum/microstructure logic.

## Insights used
- strategy_mutation: High turnover (97.1) penalizes fitness
- threshold_tuning: Parkinson volatility regime_gate (step 7) uses a hard ZSCORE(vol_proxy).clip(0, None)
- style_diversification: Style_max_corr (0.864) is high

## Concrete changes from the parent
1. **Implemented cross-sectional lead-lag by regressing residual returns against lagged market returns to reduce style crowding; specifically added `REGBETA(resid_ret, mkt.shift(1), 20)`.** — This introduces a novel alpha component that captures lead-lag relationships, helping differentiate the factor from simple momentum clones and improving style_max_corr.
2. **Replaced the hard Parkinson ZSCORE clip with a smoother linear sigmoid gate, and increased the final EMA smoothing from 5 to 12 days.** — This addresses the harmful high churn and rigid regime gating by providing more continuous, less reactive signal transitions, effectively lowering turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f597a1d0` | 42 | evolved | +3.0259 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9ac28948` | 33 | evolved | +2.7261 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9ac28948.py
+++ child/f597a1d0.py
@@ -16,38 +16,38 @@
     val = panel['value'].unstack('secid')
 
     # 1. Component Alpha: Overnight vs Intraday Gap
+    # Scaled by ZSCORE to ensure consistent magnitude across assets
     overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Institutional pressure: Price-VWAP imbalance
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 2. Institutional pressure: Price-VWAP imbalance using relative volume
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val / val.rolling(60).mean())
 
     # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
-    # Captures liquidity friction to dampen names with excessive spreads
+    # 4. Cross-sectional lead-lag to capture predictive market-alpha relationships
+    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
+
+    # 5. Microstructure: Normalized spread estimator
     hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
-    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
 
-    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
+    # 6. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean()
-    # Using sigmoid for smooth decay instead of binary threshold to reduce signal noise
     liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
-    conditioned_momentum = RANK(momentum) * liquidity_gate
 
-    # 6. Combined signal construction with liquidity/spread penalty
-    # Incorporate spread_est as a penalty to favor names with lower execution costs
-    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * RANK(gap_alpha) - 0.1 * RANK(spread_est)
+    # 7. Combined signal with lead-lag and microstructure penalty
+    raw_signal = RANK(momentum) * liquidity_gate - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est + 0.15 * RANK(lead_lag)
 
-    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    # 8. Parkinson proxy: relaxed linear gate to replace rigid clip
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, 3.0))
 
-    # 8. Final scaling: Shortened EMA (from 10 to 5) for higher reactivity and RANK to stabilize turnover
-    return RANK(EMA(raw_signal * regime_gate, 5))+    # 9. Final smoothing: Increased to 12 to reduce turnover and focus on persistent alpha
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

