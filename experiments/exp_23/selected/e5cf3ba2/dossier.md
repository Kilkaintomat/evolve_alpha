# Фактор `e5cf3ba2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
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

    # 1. Component Alpha: Overnight vs Intraday Gap, normalized by ZSCORE for comparability
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Relative Price-VWAP imbalance
    # Use relative volume to capture liquidity shocks vs structural size
    rel_vol = val / val.rolling(20).mean()
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator Rank-normalized
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.2)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalties
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Increased EMA window (to 10) to force persistent, slow signal evolution
    # and reduce annual turnover.
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9540 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1246 | она же до штрафа за оборот |
| `rank_ic` | +0.0363 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2266 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2350 | RankICIR на окне допуска |
| `sharpe_val` | +1.2261 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5043 | Calmar там же |
| `mdd_val` | +0.2823 | максимальная просадка там же |
| `b2_sharpe` | +2.3756 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3991 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0736 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.2453 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9441 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1a81f1b3`; explore=`9ac28948`; inspirations=`f39c5d53`, `52d43b58`

## Why this mutation
The signal turnover is currently too high. I will introduce a rank-based turnover constraint and switch to a more responsive relative-volume-based microstructure penalty to improve the signal-to-noise ratio and stabilize the factor, addressing the excessive turnover reported in lineages.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (97.1) penalizes fitness; factor_autocorr_raw is 0.871, below the 0.9 threshold. Increase EMA window in step 8 or add a Rank-based turnover constraint to force slow, persistent signal evolution.
- [strategy_mutation][beneficial][medium]: The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.

## Concrete changes from the parent
1. **Implemented a relative volume-based microstructure penalty and increased smoothing window to lower turnover.** — Replacing raw volume with relative volume (val / moving average) better isolates institutional liquidity shocks. Increasing the EMA window ensures that the signal evolution is persistent, lowering turnover-related penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e5cf3ba2` | 35 | evolved | +2.9540 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1a81f1b3.py
+++ child/e5cf3ba2.py
@@ -7,6 +7,7 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -14,38 +15,39 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    # 1. Component Alpha: Overnight vs Intraday Gap, normalized by ZSCORE for comparability
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Institutional pressure: Relative Price-VWAP imbalance
+    # Use relative volume to capture liquidity shocks vs structural size
+    rel_vol = val / val.rolling(20).mean()
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
 
-    # 3. Residual Momentum: 60-day window for stability
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Dynamic Liquidity Gate: Amihud intensity relative to 252-day trailing distribution
+    # 4. Microstructure: Corwin-Schultz spread estimator Rank-normalized
+    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
+    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
+
+    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    # Use 252-day rolling percentile to determine liquidity participation
-    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.2)))
+    conditioned_momentum = RANK(momentum) * liquidity_gate
 
-    # 5. Liquidity-Beta interaction for mechanism differentiation
-    # Capture sensitivity to idiosyncratic liquidity shocks
-    liq_beta = REGBETA(ret, amihud_rel, 60)
-    
-    # 6. Combined Signal with microstructure penalty and dynamic gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha) + 0.1 * RANK(liq_beta)
+    # 6. Combined signal construction with liquidity/spread penalties
+    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est
 
-    # 7. Parkinson Regime adjustment for volatility-aware scaling
+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 8. Final smoothing and cross-sectional normalization
-    # Adjusting EMA window to 3 to optimize turnover without excessive noise
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 8. Final scaling: Increased EMA window (to 10) to force persistent, slow signal evolution
+    # and reduce annual turnover.
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

