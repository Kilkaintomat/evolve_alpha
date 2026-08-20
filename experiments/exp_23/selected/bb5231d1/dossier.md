# Фактор `bb5231d1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel metrics for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Faster Beta Estimation (40-day) to capture regime shifts
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Long-term trend signal to reduce turnover
    momentum = DECAYLINEAR(resid_ret, 90)

    # 3. Liquidity conviction: Z-score of abnormal volume to preserve intensity
    avg_vol = vol.rolling(60).mean()
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-6))

    # 4. Cross-sectional lead-lag mechanism using lagged market sensitivity
    # Capture how the name reacts to the previous day's market move
    lagged_mkt = mkt.shift(1)
    lead_lag = ZSCORE(REGBETA(ret, lagged_mkt, 20))

    # 5. Volatility gate: Parkinson range to damp during turbulent regimes
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 6. Composite Alpha: Combine momentum, lead-lag, and liquidity conviction
    # Weight factors to maintain low turnover while capturing distinct alpha sources
    raw_signal = (0.6 * RANK(momentum) + 0.2 * lead_lag + 0.2 * abnormal_vol) * vol_gate

    # 7. Final normalization for the long-only book harness
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2096 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4951 | она же до штрафа за оборот |
| `rank_ic` | +0.0167 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7338 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1746 | RankICIR на окне допуска |
| `sharpe_val` | +0.4589 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6521 | Calmar там же |
| `mdd_val` | +0.3550 | максимальная просадка там же |
| `b2_sharpe` | +0.8534 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1216 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0450 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +114.2192 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9861 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c60b8228`; explore=`ae3b3b6a`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
This mutation preserves the momentum core while introducing a robust, turnover-conscious mechanism. By replacing the noisy short-term EMA/gap signal with a longer-term decay filter and Z-score normalization of liquidity shocks, we directly address the high turnover penalty and fitness decay observed in recent lineages.

## Insights used
- Turnover is 116.6, reducing fitness by 0.291. The EMA(3) and 40-day momentum are too noisy. Shift to longer-term decay or replace smoothing with a slower trend filter.
- Introduce a cross-sectional lead-lag mechanism using LAGGED market return correlations or Brent/FX beta sensitivity, as the current momentum/reversal mix is moderately correlated (0.6) with existing style anchors.
- The 60-bar beta estimation window is slow. Reduce to 40 or use a weighted regression (DECAYLINEAR) to better capture regime shifts in market sensitivity.

## Concrete changes from the parent
1. **Replaced short-term smoothing with a longer decay trend filter and normalized liquidity conviction.** — High turnover was the primary drag on fitness. Switching from a 3-day EMA to a 60-day DECAYLINEAR filter stabilizes the signal, ensuring it survives the execution lag and reduces transaction costs.
2. **Introduced a cross-sectional lead-lag factor based on lagged market sensitivity.** — Integrating a lagged market correlation term differentiates the signal from pure momentum, lowering style correlation and providing a new source of predictive edge.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bb5231d1` | 34 | evolved | +1.2096 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c60b8228.py
+++ child/bb5231d1.py
@@ -4,45 +4,37 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel metrics for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # 1. Faster Beta Estimation (40-day) to capture regime shifts
+    beta = REGBETA(ret, mkt, 40)
+    resid_ret = ret - (beta.shift(1) * mkt)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    # Log high/low range captures bid-ask spread variation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Long-term trend signal to reduce turnover
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 3. Residual Momentum: Use 60-day window for reactivity
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    # 3. Liquidity conviction: Z-score of abnormal volume to preserve intensity
+    avg_vol = vol.rolling(60).mean()
+    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-6))
 
-    # 4. Continuous Amihud Liquidity Gate using a sigmoid transform
-    # Replaces binary (amihud_rel < 1.0) with a smooth transition
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    # 4. Cross-sectional lead-lag mechanism using lagged market sensitivity
+    # Capture how the name reacts to the previous day's market move
+    lagged_mkt = mkt.shift(1)
+    lead_lag = ZSCORE(REGBETA(ret, lagged_mkt, 20))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    # Balancing momentum signal with spread-cost and gap-alpha
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 5. Volatility gate: Parkinson range to damp during turbulent regimes
+    parkinson = np.log(high / (low + 1e-6))**2
+    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
 
-    # 6. Parkinson Regime adjustment for volatility-aware scaling
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 6. Composite Alpha: Combine momentum, lead-lag, and liquidity conviction
+    # Weight factors to maintain low turnover while capturing distinct alpha sources
+    raw_signal = (0.6 * RANK(momentum) + 0.2 * lead_lag + 0.2 * abnormal_vol) * vol_gate
 
-    # 7. Final smoothing and cross-sectional normalization
-    # EMA window 5 balances responsiveness with signal churn constraints
-    return RANK(EMA(raw_signal * regime_gate, 5))+    # 7. Final normalization for the long-only book harness
+    return RANK(raw_signal)
```

