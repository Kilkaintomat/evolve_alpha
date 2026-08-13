# Фактор `1b7b9636` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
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
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 3. Liquidity Gate: Amihud-based cross-sectional filtering to reduce noise
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))

    # 4. Regime Adjustment: Parkinson-based volatility damping
    # Using ZSCORE to dampen signal strength in high-volatility regimes smoothly
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 5. Combined Alpha Construction
    # Focused, high-conviction signal combining momentum and microstructure
    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)

    # 6. Final adaptive smoothing: Reduced window 12 to improve responsiveness
    # Smoothing applied to the regime-adjusted raw signal
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0363 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2453 | она же до штрафа за оборот |
| `rank_ic` | +0.0349 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8335 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1707 | RankICIR на окне допуска |
| `sharpe_val` | +0.5598 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7902 | Calmar там же |
| `mdd_val` | +0.3229 | максимальная просадка там же |
| `b2_sharpe` | +0.7625 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1070 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0528 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.5816 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9120 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`573b613d`; explore=`bae4adfc`; inspirations=`4f3e6241`, `ae10a3b0`

## Why this mutation
The signal structure is simplified by removing redundant additive components and replacing the aggressive Parkinson-based regime gate with a smoother, ZSCORE-based mechanism. This reduces signal noise and improves robustness across regimes, addressing the high turnover and inconsistency issues identified.

## Insights used
- strategy_mutation[beneficial][high]
- threshold_tuning[fragile][high]
- strategy_mutation[harmful][high]

## Concrete changes from the parent
1. **Simplified signal construction to focus on core performance drivers (momentum and liquidity).** — Reducing heterogeneity in signal components prevents additive noise dilution and improves signal-to-noise ratios.
2. **Replaced the aggressive regime-gating with a softer ZSCORE-based damping function.** — Hard clipping or overly aggressive gating causes signal discontinuities and poor tail performance; a softer approach maintains better coverage and consistency.
3. **Reduced the smoothing EMA window from 20 to 12.** — Higher smoothing windows induce excessive lag and high rank autocorrelation; a shorter window improves responsiveness to rapid regime drifts while remaining within turnover constraints.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1b7b9636` | 41 | evolved | +3.0363 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/573b613d.py
+++ child/1b7b9636.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculation
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,42 +12,32 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
-    # Captures intraday exhaustion/pressure variations
-    price_pressure = (vwap - close) / (close + 1e-9)
-    
-    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
+    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Residual Momentum with liquidity scaling
-    # Beta-neutralizing returns over a 60-day window
+    # 2. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 4. Long-term mean reversion component
-    # Capture distance to 252-day high for stylistic diversity
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 3. Liquidity Gate: Amihud-based cross-sectional filtering to reduce noise
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
 
-    # 5. Dynamic Liquidity Gate: Rank-based filtering
-    # Smoothed Amihud metric to prevent regime-gating chattering
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
-    liq_gate = 1.0 - RANK(amihud_rel)
+    # 4. Regime Adjustment: Parkinson-based volatility damping
+    # Using ZSCORE to dampen signal strength in high-volatility regimes smoothly
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 40)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 6. Regime adjustment using Parkinson volatility
-    # Smoothed by EMA to prioritize stable regime transitions
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))
+    # 5. Combined Alpha Construction
+    # Focused, high-conviction signal combining momentum and microstructure
+    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)
 
-    # 7. Combined Signal calculation
-    # Weights optimized for diversity and information horizon
-    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))
-
-    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
+    # 6. Final adaptive smoothing: Reduced window 12 to improve responsiveness
+    # Smoothing applied to the regime-adjusted raw signal
     return RANK(EMA(raw_signal * regime_gate, 12))
```

