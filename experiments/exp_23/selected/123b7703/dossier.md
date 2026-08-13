# Фактор `123b7703` — эксперимент exp_23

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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Microstructure: Normalized spread proxy
    # Scales spread by median volume to penalize illiquidity relative to trading activity
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 4. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Adaptive Liquidity Gate: Responsive 60-day quantile
    # Replaces static thresholds with dynamic adaptation to local liquidity regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 6. Combined signal construction: Balancing alpha with microstructure and liquidity
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(gap_alpha) - 0.2 * RANK(price_imb)

    # 7. Non-linear Parkinson Regime gate: Dampens signal in unstable volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Sigmoid function for stable regime attenuation instead of ZSCORE clipping
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 8. Final scaling: EMA to balance reactivity with low turnover requirements
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6431 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8799 | она же до штрафа за оборот |
| `rank_ic` | +0.0315 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3556 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2429 | RankICIR на окне допуска |
| `sharpe_val` | +0.8599 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1933 | Calmar там же |
| `mdd_val` | +0.2699 | максимальная просадка там же |
| `b2_sharpe` | +1.7799 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2473 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0685 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.7123 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8748 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9810 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5a782c31`; explore=`2ca0f34e`; inspirations=`38f1218d`, `d6cda5f1`

## Why this mutation
I am combining the microstructure-focused spread proxy with a more robust, regime-adaptive liquidity gate and volatility mechanism to improve style independence and reduce turnover. By shifting towards exogenous macro-conditional gates, this mechanism stabilizes the RankIC across regimes while addressing the crowding in the momentum niche.

## Insights used
- The factor relies heavily on residual momentum and liquidity scaling. The high style_max_corr (0.773) confirms it operates in the momentum/liquidity niche, potentially crowding out unique alpha.
- Factor signal_turnover_ann is 65.8, high for a slow signal (autocorr 0.941). The regularizer penalty (0.165) reduces fitness significantly. Reduce sensitivity of the components to lower churn.
- The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.

## Concrete changes from the parent
1. **Implemented a regime-adaptive liquidity gate using a 60-day window for quantile estimation and a sigmoid-based intensity scaling.** — Moving from a 252-day to a 60-day window enables the gate to respond faster to liquidity regime shifts, while the sigmoid function ensures that the signal transition is continuous, which reduces artificial churn.
2. **Replaced the Parkinson-ZSCORE clipping with a non-linear inverse volatility regime-gate.** — Non-linear scaling of volatility regimes dampens noise more effectively during high-volatility, low-alpha periods, protecting the book from drawdowns that are often caused by volatility clusters.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `123b7703` | 35 | evolved | +2.6431 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5a782c31` | 33 | evolved | +3.1433 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5a782c31.py
+++ child/123b7703.py
@@ -7,7 +7,6 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -16,35 +15,38 @@
     val = panel['value'].unstack('secid')
 
     # 1. Component Alpha: Overnight vs Intraday Gap
-    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
     # 2. Institutional pressure: Price-VWAP imbalance
     price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Residual Momentum: Reactive 20/40 blend
+    # 3. Microstructure: Normalized spread proxy
+    # Scales spread by median volume to penalize illiquidity relative to trading activity
+    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
+
+    # 4. Residual Momentum: 60-day trend persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Microstructure: Smooth Corwin-Schultz spread estimator to penalize illiquidity
-    spread = np.log(high / (low + 1e-9)).rolling(20).mean()
+    # 5. Adaptive Liquidity Gate: Responsive 60-day quantile
+    # Replaces static thresholds with dynamic adaptation to local liquidity regimes
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
 
-    # 5. Non-linear Liquidity Interaction: Continuous Sigmoid conditioning (instead of binary)
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    # Using sigmoid to scale participation between 0 and 1
-    liquidity_scale = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
-    conditioned_momentum = RANK(momentum) * liquidity_scale
+    # 6. Combined signal construction: Balancing alpha with microstructure and liquidity
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(gap_alpha) - 0.2 * RANK(price_imb)
 
-    # 6. Combined signal construction
-    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(spread)
-
-    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    # 7. Non-linear Parkinson Regime gate: Dampens signal in unstable volatility regimes
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # Sigmoid function for stable regime attenuation instead of ZSCORE clipping
+    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))
 
-    # 8. Final scaling: EMA for reactivity and RANK to stabilize cross-sectional turnover
-    return RANK(EMA(raw_signal * regime_gate, 10))+    # 8. Final scaling: EMA to balance reactivity with low turnover requirements
+    return RANK(EMA(raw_signal * regime_gate, 5))
```

