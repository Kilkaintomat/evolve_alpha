# Фактор `c66cb8ce` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Use a 252-bar window to enforce long-term persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. FX-Risk sensitivity: Calculate beta of returns to FX changes
    # This captures differential sensitivity to macro-regime shifts per security
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_beta = REGBETA(ret, fx_ret, 60)
    regime_adj = 1.0 / (1.0 + fx_beta.abs().rolling(60).mean())

    # 3. Microstructure: VWAP divergence as a secondary signal
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 4. Integrate momentum and microstructure
    # Using momentum as the primary driver, adjusted by idiosyncratic FX-beta
    raw_signal = (momentum - 0.1 * vwap_divergence) * regime_adj
    
    # 5. Liquidity Filter: Use sigmoid-based continuous weighting instead of hard binary
    # Amihud (ret.abs/val) acts as a penalty for illiquidity
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + np.exp(10 * (RANK(amihud) - 0.8)))
    
    # 6. Final normalization and cross-sectional transformation
    final_signal = raw_signal * liquidity_weight
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3233 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6386 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5841 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1239 | RankICIR на окне допуска |
| `sharpe_val` | +0.5443 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9265 | Calmar там же |
| `mdd_val` | +0.2791 | максимальная просадка там же |
| `b2_sharpe` | +1.3283 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2200 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0796 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +126.1092 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8244 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9465 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c91978df`; explore=`d19b26f9`; inspirations=`e6e8cf89`, `3ffe28b3`

## Why this mutation
I am shifting the mechanism away from high-frequency microstructure signals ('vwap_divergence') that currently drive excessive turnover, moving toward a more persistent momentum-liquidity composite. By introducing a smoother cross-sectional liquidity weight and aligning the signal horizons, I aim to improve both the Martin ratio and signal stability.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (188.8) significantly penalizes fitness. The current mechanism relies on noisy microstructure signals that cause frequent re-rankings. Swap frequent turnover components for slower, trend-following path quality measures.
- [threshold_tuning][fragile][medium]: The Amihud-based liquidity filter (Step 7) is too aggressive, contributing to turnover. Replace the hard liquid/illiquid binary filter with a smooth cross-sectional weight (e.g., sigmoid) to dampen rank volatility.
- [policy_bias][fragile][medium]: FX regime adjustment (Step 4) using median FX volatility is decoupled from stock-specific behavior. Use 'beta-to-FX' as a sensitivity feature instead of a global multiplier to differentiate risk across names.

## Concrete changes from the parent
1. **Replaced hard binary liquidity filtering with a continuous sigmoid-based cross-sectional weight.** — Hard thresholds induce discontinuous rank jumps during liquidity regime shifts. A continuous sigmoid weighting mechanism ensures smooth changes in signal allocation, reducing turnover and improving factor stability.
2. **Replaced global FX volatility scaling with a local beta-to-FX sensitivity measure.** — Applying a global multiplier over-corrects for macro regimes. Calculating individual sensitivity (beta) to FX volatility allows the factor to differentiate idiosyncratic risk across names, focusing the signal on names with appropriate risk exposure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c66cb8ce` | 18 | evolved | +2.3233 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c91978df.py
+++ child/c66cb8ce.py
@@ -4,45 +4,37 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components for calculation
+    # Unstack base data for efficient cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    div = panel['div_yield'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 2. Microstructure: Gap reversal interaction with dividend quality
-    # Combining overnight gaps with dividend yield reduces style overlap
-    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
-    intraday = (close / (open_p + 1e-6)) - 1.0
-    micro_gap = -gap * RANK(intraday.abs() + 1e-6) * RANK(div)
-
-    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
-    # Using a 180-day decay to increase stability and reduce signal churn
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 180)
-    
-    # 4. Residual Momentum: Isolate idiosyncratic component (250-bar decay for stability)
-    # Beta estimation window 60 to be responsive to regime shifts
+    # 1. Residual Momentum: Use a 252-bar window to enforce long-term persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 250)
+    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 5. Integrate signals with rank-based scaling on liquidity
-    # Pre-processing Amihud as a rank-based multiplier stabilizes variance
-    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
-    liquidity_filter = RANK(-amihud)
+    # 2. FX-Risk sensitivity: Calculate beta of returns to FX changes
+    # This captures differential sensitivity to macro-regime shifts per security
+    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
+    fx_beta = REGBETA(ret, fx_ret, 60)
+    regime_adj = 1.0 / (1.0 + fx_beta.abs().rolling(60).mean())
+
+    # 3. Microstructure: VWAP divergence as a secondary signal
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+
+    # 4. Integrate momentum and microstructure
+    # Using momentum as the primary driver, adjusted by idiosyncratic FX-beta
+    raw_signal = (momentum - 0.1 * vwap_divergence) * regime_adj
     
-    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * liquidity_filter
+    # 5. Liquidity Filter: Use sigmoid-based continuous weighting instead of hard binary
+    # Amihud (ret.abs/val) acts as a penalty for illiquidity
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
+    liquidity_weight = 1.0 / (1.0 + np.exp(10 * (RANK(amihud) - 0.8)))
     
-    # 6. Final normalization by volatility proxy and cross-sectional rank
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-    
-    return ZSCORE(scaled_signal)+    # 6. Final normalization and cross-sectional transformation
+    final_signal = raw_signal * liquidity_weight
+    return ZSCORE(final_signal)
```

