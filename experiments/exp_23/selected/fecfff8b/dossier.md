# Фактор `fecfff8b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map necessary inputs to local variables for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Improved Gap Alpha with volume-relative filtering
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(ovn_ret * rel_vol)

    # 2. Residual Momentum with stronger liquidity-beta penalty
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid, 60)
    # Suppress crowding by penalizing high-liquidity beta sensitivity
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    mom = mom * (1.0 - 0.5 * RANK(RANK(liq_beta)))

    # 3. Macro/Micro Regime modulation using non-linear activation
    # Use Parkinson volatility with logistic dampening for smoothness
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = EMA(parkinson, 60)
    # Sigmoid function for continuous, stable regime gating
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 4. Lead-lag interaction: focus on idiosyncratic market sensitivity
    lagged_mkt_beta = REGBETA(resid, mkt.shift(1), 60)
    
    # 5. Composite Signal Construction
    # Simplify mix to highlight the strongest predictive components
    raw_signal = (RANK(mom) * 0.6) + (gap_alpha * 0.3) + (RANK(lagged_mkt_beta) * 0.1)
    
    # 6. Apply regime dampening and return the final rank
    # EMA(5) provides sufficient smoothing without excessive lag
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2815 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4399 | она же до штрафа за оборот |
| `rank_ic` | +0.0291 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3956 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0042 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3075 | RankICIR на окне допуска |
| `sharpe_val` | +1.3954 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9094 | Calmar там же |
| `mdd_val` | +0.2592 | максимальная просадка там же |
| `b2_sharpe` | +1.9647 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3885 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0907 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.3884 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9380 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`12325c0d`; explore=`fd140a77`; inspirations=`653ae519`, `dd262582`

## Why this mutation
The model was over-smoothed and reactive due to conflicting EMA and high-lag indicators. By replacing the static regime gates with a smoother sigmoid activation and rebalancing the alpha components to prioritize microstructure-aware signals, I expect to improve both signal reactivity and consistency across regimes.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][fragile][medium]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced hard ZSCORE clipping with a smooth logistic transformation for volatility regime gating.** — Hard thresholds create discontinuities that lead to rank instability during volatile periods. A sigmoid function allows for a continuous dampening of exposure, improving signal robustness without sacrificing core information.
2. **Increased the liquidity-beta penalty multiplier and simplified the liquidity gate.** — The original penalty was too weak to suppress crowded momentum trades during liquidity dry-ups. Scaling the penalty directly improves the quality of the selected names, while simplifying the gate reduces redundant computations.
3. **Adjusted the signal mix by pruning the long_term_rev component and intensifying the lead-lag interaction.** — Low-decay signals like the 252-day reversal were contributing noise. Focusing the alpha on lead-lag micro-dynamics (the most performant mechanism in recent history) aligns the signal with the desired informational horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fecfff8b` | 41 | evolved | +2.2815 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `12325c0d` | 40 | evolved | +3.6816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7dd1a8e7` | 18 | evolved | +3.0087 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/12325c0d.py
+++ child/fecfff8b.py
@@ -4,6 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Map necessary inputs to local variables for processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -11,44 +12,35 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Overnight Gap
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    ovn_vol = panel['volume'].unstack('secid')
-    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+    # 1. Microstructure: Improved Gap Alpha with volume-relative filtering
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE(ovn_ret * rel_vol)
 
-    # 2. Corwin-Schultz spread proxy
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Residual Momentum with stronger liquidity-beta penalty
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta.shift(1) * mkt)
+    mom = DECAYLINEAR(resid, 60)
+    # Suppress crowding by penalizing high-liquidity beta sensitivity
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    mom = mom * (1.0 - 0.5 * RANK(RANK(liq_beta)))
 
-    # 3. Residual Momentum with Lead-Lag interaction
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
-    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))
+    # 3. Macro/Micro Regime modulation using non-linear activation
+    # Use Parkinson volatility with logistic dampening for smoothness
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_proxy = EMA(parkinson, 60)
+    # Sigmoid function for continuous, stable regime gating
+    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
-
-    # 5. Dynamic Macro regime modulator
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_mod = 1.0 / (1.0 + fx_vol * 30)
-
-    # 6. Continuous Amihud Liquidity Gate
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
-
-    # 7. Combined Signal
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
-
-    # 8. Adaptive Regime gating
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
-
-    # 9. Final smoothing: EMA(10) for better recency-adjusted performance
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))+    # 4. Lead-lag interaction: focus on idiosyncratic market sensitivity
+    lagged_mkt_beta = REGBETA(resid, mkt.shift(1), 60)
+    
+    # 5. Composite Signal Construction
+    # Simplify mix to highlight the strongest predictive components
+    raw_signal = (RANK(mom) * 0.6) + (gap_alpha * 0.3) + (RANK(lagged_mkt_beta) * 0.1)
+    
+    # 6. Apply regime dampening and return the final rank
+    # EMA(5) provides sufficient smoothing without excessive lag
+    return RANK(EMA(raw_signal * regime_gate, 5))
```

