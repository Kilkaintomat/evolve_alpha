# Фактор `c3daa96c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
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

    # 3. Soft Liquidity Gate: Amihud-based filter using a softer sigmoid to reduce binary turnover
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0))) # Reduced intensity from 8.0 to 4.0

    # 4. Regime Adjustment: Parkinson-based volatility damping without hard clipping
    # Using a soft sigmoid (logistic) instead of clip(0, None) to maintain signal for low-vol assets
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) - 1.0)) # Softened regime damping

    # 5. Combined Alpha Construction: Weighted momentum, microstructure, and gating
    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)

    # 6. Final adaptive smoothing: Increased EMA window from 12 to 20 to lower annual turnover
    # This balances response time with the turnover constraints observed in the parent
    return RANK(EMA(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9355 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0909 | она же до штрафа за оборот |
| `rank_ic` | +0.0337 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2231 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1809 | RankICIR на окне допуска |
| `sharpe_val` | +0.7397 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0544 | Calmar там же |
| `mdd_val` | +0.2869 | максимальная просадка там же |
| `b2_sharpe` | +0.8632 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1266 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0670 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.1368 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9530 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`2f211336`; explore=`1b7b9636`; inspirations=`197ef987`, `a88b33be`

## Why this mutation
I am introducing a smoother, range-based liquidity gate and replacing the rigid binary clip with a soft-threshold regime adjustment to manage the high turnover discovered in the parent program. This structure aims to balance the responsiveness of the momentum component with the volatility-dampening needed for better drawdown consistency, addressing the poor Martin ratio while preserving the successful microstructure signal.

## Insights used
- liquidity_gate][rigid][medium]
- regime_damping][fragile][medium]
- strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the binary hard-clipped liquidity and regime gates with soft-sigmoid transformations.** — Binary clips create dead zones that cause discontinuous factor values when assets cross thresholds; soft-sigmoid gating ensures a continuous intensity adjustment, which reduces churn and improves signal stability.
2. **Increased the primary factor EMA smoothing window and softened the liquidity gate coefficient.** — Higher smoothing reduces the high annual signal turnover (83.6), directly targeting the excess churn identified in the parent metrics, while the softened gate coefficient prevents overly aggressive trading based on transient liquidity shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c3daa96c` | 44 | evolved | +2.9355 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2f211336` | 43 | evolved | +2.6949 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cdfeadf9` | 42 | evolved | +2.9534 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 14 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f211336.py
+++ child/c3daa96c.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,34 +12,31 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Capture overnight microstructure mean-reversion
+    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Volume-Price Divergence: robust Z-score of raw return/volume ratio
-    vol_change = (val / val.shift(1)) - 1.0
-    vp_div = ZSCORE(ret / (vol_change.abs() + 1e-6))
-
-    # 3. Residual momentum with R^2-based path quality filter (15-day window for responsiveness)
+    # 2. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 15) * RANK(RSQUARE_T(resid_ret, 60))
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    low_vol = -RANK(EMA(parkinson, 20))
+    # 3. Soft Liquidity Gate: Amihud-based filter using a softer sigmoid to reduce binary turnover
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0))) # Reduced intensity from 8.0 to 4.0
 
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
+    # 4. Regime Adjustment: Parkinson-based volatility damping without hard clipping
+    # Using a soft sigmoid (logistic) instead of clip(0, None) to maintain signal for low-vol assets
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 40)
+    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) - 1.0)) # Softened regime damping
 
-    # 6. Combined signal with optimized component weights
-    # We emphasize momentum and gap alpha while adding low-vol and VP divergence
-    raw_signal = (0.35 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.2 * low_vol) * regime_adj
+    # 5. Combined Alpha Construction: Weighted momentum, microstructure, and gating
+    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)
 
-    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
-    # Faster decay helps match the 11-bar RankIC decay horizon
-    return RANK(DECAYLINEAR(raw_signal, 12))+    # 6. Final adaptive smoothing: Increased EMA window from 12 to 20 to lower annual turnover
+    # This balances response time with the turnover constraints observed in the parent
+    return RANK(EMA(raw_signal * regime_gate, 20))
```

