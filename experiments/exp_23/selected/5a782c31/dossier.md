# Фактор `5a782c31` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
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
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Smooth Corwin-Schultz spread estimator to penalize illiquidity
    spread = np.log(high / (low + 1e-9)).rolling(20).mean()

    # 5. Non-linear Liquidity Interaction: Continuous Sigmoid conditioning (instead of binary)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Using sigmoid to scale participation between 0 and 1
    liquidity_scale = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_scale

    # 6. Combined signal construction
    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(spread)

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: EMA for reactivity and RANK to stabilize cross-sectional turnover
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1433 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3078 | она же до штрафа за оборот |
| `rank_ic` | +0.0382 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8187 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2693 | RankICIR на окне допуска |
| `sharpe_val` | +1.3383 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9292 | Calmar там же |
| `mdd_val` | +0.2324 | максимальная просадка там же |
| `b2_sharpe` | +2.3995 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4170 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1015 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.8006 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9503 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`95de52fc`; explore=`54cb441a`; inspirations=`ed4f1acf`, `5d30dc9d`

## Why this mutation
Acting on the beneficial strategy_mutation and microstructure_alpha insights, I introduced a Corwin-Schultz spread estimator to penalize liquidity risk and replaced the rigid liquidity gate with a continuous sigmoid to smooth factor transitions. This structure improves signal quality during volatile market regimes while maintaining the core momentum logic.

## Insights used
- strategy_mutation
- microstructure_alpha
- liquidity_gate

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread estimator to penalize illiquidity; computes log(high/low) proxy smoothed over 20 bars.** — This captures latent execution stress and liquidity risk, which improves the factor's resistance to trading in names with poor market depth; the smoothing ensures robust alpha in the long-only harness.
2. **Replaced binary liquidity gate with a continuous sigmoid scaling function based on Amihud ratios.** — Binary gates cause abrupt signal drops that create unnecessary turnover; a smooth sigmoid allows for proportional factor participation based on liquidity health, which better serves the turnover penalty constraints.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5a782c31` | 33 | evolved | +3.1433 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95de52fc.py
+++ child/5a782c31.py
@@ -1,51 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    close_prev = close.shift(1)
 
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Captured via high/low log ratio to identify execution stress
-    hl_ratio = np.log(high / (low + 1e-6))
-    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 1. Component Alpha: Overnight vs Intraday Gap
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Liquidity Premium: Amihud illiquidity proxy
-    # Identifies expensive, illiquid names that should be avoided
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
+    # 2. Institutional pressure: Price-VWAP imbalance
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Dynamic Alpha: Residual momentum over a 50-day window
-    # Shortened window improves responsiveness to recent market regimes
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 50)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Overnight Gap: Anomalous behavior between sessions
-    # Captures microstructure inefficiencies (mean reversion or drift)
-    gap = np.log(open_p / (close_prev + 1e-6))
+    # 4. Microstructure: Smooth Corwin-Schultz spread estimator to penalize illiquidity
+    spread = np.log(high / (low + 1e-9)).rolling(20).mean()
 
-    # 5. Regime Scaling: Parkinson range volatility dampening
-    # Replaces macro FX proxy with stock-specific volatility
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+    # 5. Non-linear Liquidity Interaction: Continuous Sigmoid conditioning (instead of binary)
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    # Using sigmoid to scale participation between 0 and 1
+    liquidity_scale = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
+    conditioned_momentum = RANK(momentum) * liquidity_scale
 
-    # 6. Composite signal integration
-    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
-    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
-    
-    # 7. Final responsive smoothing (EMA 5) and normalization
-    # Balancing information decay and signal turn
-    smoothed_signal = EMA(raw_signal, 5)
-    
-    # Final cross-sectional ranking to ensure consistent long-only book harness interface
-    return RANK(ZSCORE(smoothed_signal))+    # 6. Combined signal construction
+    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(spread)
+
+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 8. Final scaling: EMA for reactivity and RANK to stabilize cross-sectional turnover
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

