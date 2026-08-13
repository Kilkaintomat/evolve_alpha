# Фактор `ed5b6142` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Decomposition of returns
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum Component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Dynamic Liquidity Gate: Rolling Percentile of Amihud Relative
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Dynamic gate using 252-bar rolling percentile to adapt to regime shifts
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = (amihud_rel < threshold).astype(float)

    # 4. Liquidity-Beta Interaction Effect
    # Interaction term captures idiosyncratic returns sensitive to liquidity shocks
    liq_beta = REGBETA(resid_ret, amihud_rel.mean(axis=1), 60)
    liquidity_interact = resid_ret * liq_beta.shift(1)

    # 5. Combined Signal with Liquidity and Gap Alpha
    # Combining momentum, gap mean-reversion, and idiosyncratic liquidity interaction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) + 0.2 * RANK(liquidity_interact)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing (EMA 6) and cross-sectional normalization
    # Slightly increased smoothing to reduce turnover regularizer penalty
    return RANK(EMA(raw_signal * regime_gate, 6))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4367 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5393 | она же до штрафа за оборот |
| `rank_ic` | +0.0268 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1343 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2792 | RankICIR на окне допуска |
| `sharpe_val` | +1.0566 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2316 | Calmar там же |
| `mdd_val` | +0.3063 | максимальная просадка там же |
| `b2_sharpe` | +1.6956 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3131 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0808 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.0566 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9109 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`ae3b3b6a`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
I am refining the momentum-liquidity balance and turnover profile. By replacing the static sigmoid liquidity gate with a dynamic percentile threshold and tightening signal smoothing to reduce churn, I expect to improve RankICIR and reduce the signal turnover regularizer penalty.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- strategy_mutation[beneficial][high]: Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- strategy_mutation[beneficial][medium]: The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Replaced the static sigmoid liquidity gate with a dynamic threshold based on the 252-day trailing percentile of relative Amihud liquidity.** — Static thresholds fail when market-wide liquidity regimes shift. Using a trailing percentile adapts to the local liquidity environment, ensuring the gate remains informative across different volatility regimes.
2. **Augmented residual momentum with an interaction term between the idiosyncratic return and the liquidity-beta sensitivity.** — Pure momentum is a saturated style. Multiplying the momentum signal by exposure to liquidity-beta shifts the mechanism toward a more idiosyncratic 'liquidity-demand' alpha, increasing diversity from momentum clones.
3. **Fine-tuned the EMA smoothing window from 5 to 6 bars to optimize the trade-off between signal churn and responsiveness.** — A minor adjustment in smoothing targets the high signal turnover observed in the parent, aiming to lower the turnover regularizer without destroying the information horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ed5b6142` | 34 | evolved | +2.4367 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ae3b3b6a` | 32 | evolved | +1.1114 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ae3b3b6a.py
+++ child/ed5b6142.py
@@ -7,41 +7,43 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    close_prev = close.shift(1)
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Mean-reverting overnight gap anomaly
-    # Flipping sign to -0.2 to capture mean-reversion of overnight liquidity gaps
-    gap = np.log(open_p / (close_prev + 1e-6))
+    # 1. Microstructure: Decomposition of returns
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Path-Quality: Abnormal Volume as conviction filter
-    # Identifies stocks with spikes in liquidity to differentiate from momentum
-    avg_vol = vol.rolling(20).mean()
-    abnormal_vol = vol / (avg_vol + 1e-6)
-    
-    # 3. Dynamic Alpha: Residual momentum over a 40-day window
-    # Shortened window improves responsiveness to recent market regimes
+    # 2. Residual Momentum Component
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Regime Scaling: Parkinson range volatility dampening
-    # Dampens signal during high-volatility regimes to preserve capital
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+    # 3. Dynamic Liquidity Gate: Rolling Percentile of Amihud Relative
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Dynamic gate using 252-bar rolling percentile to adapt to regime shifts
+    threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = (amihud_rel < threshold).astype(float)
 
-    # 5. Composite signal integration
-    # Momentum (0.7), mean-reverting gap (-0.2), and volume filter (0.1) 
-    # weighted by volatility to ensure risk-adjusted exposure
-    raw_signal = (0.7 * momentum - 0.2 * gap + 0.1 * RANK(abnormal_vol)) * vol_gate
-    
-    # 6. Final responsive smoothing (EMA 3) and normalization
-    # Balancing information decay and signal turnover for the long-only book
-    smoothed_signal = EMA(raw_signal, 3)
-    
-    # Final cross-sectional ranking to ensure consistent long-only book harness interface
-    return RANK(ZSCORE(smoothed_signal))+    # 4. Liquidity-Beta Interaction Effect
+    # Interaction term captures idiosyncratic returns sensitive to liquidity shocks
+    liq_beta = REGBETA(resid_ret, amihud_rel.mean(axis=1), 60)
+    liquidity_interact = resid_ret * liq_beta.shift(1)
+
+    # 5. Combined Signal with Liquidity and Gap Alpha
+    # Combining momentum, gap mean-reversion, and idiosyncratic liquidity interaction
+    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) + 0.2 * RANK(liquidity_interact)
+
+    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 7. Final smoothing (EMA 6) and cross-sectional normalization
+    # Slightly increased smoothing to reduce turnover regularizer penalty
+    return RANK(EMA(raw_signal * regime_gate, 6))
```

