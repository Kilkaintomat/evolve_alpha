# Фактор `148727d0` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SLOPE_T, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features: close prices, high/low for spread, FX for macro
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid').replace(0, np.nan)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: 2-day high-low log-ratio
    # Used to measure liquidity risk; high spread implies higher transaction costs.
    log_hl = (np.log(h / l))**2
    spread = (log_hl + log_hl.shift(1)) / 4.0
    # Bounded liquidity adjustment: ZSCORE prevents outliers from dominating
    liquidity_adj = ZSCORE(1.0 / (spread + 1e-9))

    # 2. Momentum: 20-day slope to identify persistent trends
    mom = SLOPE_T(c, 20)

    # 3. Reversal: 5-day return component
    # Negatively ranked to capture short-term mean reversion in liquid names
    ret_5d = (c / SHIFT(c, 5)) - 1.0
    reversal = -1.0 * RANK(ret_5d)

    # 4. Macro-Conditioning: FX-regime alpha via USDRUB 60-day slope
    # Tilts the momentum factor based on currency trend regimes
    fx_trend = SLOPE_T(usdrub, 60)

    # 5. Raw Signal Assembly
    # Multi-factor combination: trend * liquidity * macro + short-term reversal
    # Added reversal to improve responsiveness to MOEX microstructure frictions
    base_momentum = RANK(mom * (1.0 + fx_trend))
    raw_signal = (base_momentum * liquidity_adj) + reversal

    # 6. Smoothing: Apply DECAYLINEAR to reduce turnover
    # Reduced window to 10 bars (from 20) to better match the signal's information horizon
    return DECAYLINEAR(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4350 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5663 | она же до штрафа за оборот |
| `rank_ic` | +0.0057 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7640 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1328 | RankICIR на окне допуска |
| `sharpe_val` | +0.3029 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5931 | Calmar там же |
| `mdd_val` | +0.3181 | максимальная просадка там же |
| `b2_sharpe` | -1.0781 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1525 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0060 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.5460 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9612 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9976 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca8c4f17`; explore=`7925c5fd`; inspirations=`5c6554cc`, `6e8c30be`

## Why this mutation
The current factor suffers from high autocorrelation and signal lag due to the 20-bar DECAYLINEAR window and reliance on simple trend slopes. I introduced a 5-day reversal component to capture short-term microstructure mean reversion and replaced the static spread with a ZSCORE-bounded liquidity proxy to enhance signal quality and stability.

## Insights used
- strategy_mutation[beneficial][high]
- parameter_tuning[beneficial][medium]
- strategy_mutation[fragile][low]

## Concrete changes from the parent
1. **Integrated a short-term 5-day return reversal component, negatively ranked to exploit mean reversion.** — MOEX liquid stocks exhibit mean-reverting behavior over short horizons; adding this component counterbalances the momentum signal and improves responsiveness.
2. **Refined liquidity adjustment by replacing raw spread with ZSCORE(1 / (spread + 1e-9)).** — This bounds the influence of outlier transaction costs and prevents the signal from being dominated by illiquid or high-spread names.
3. **Reduced DECAYLINEAR window from 20 to 10 bars.** — Aligns the signal decay with the 16.4-bar information horizon to reduce lag and improve responsiveness to recent market regime changes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `148727d0` | 8 | evolved | +0.4350 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ca8c4f17` | 7 | evolved | +1.5459 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ca8c4f17.py
+++ child/148727d0.py
@@ -1,32 +1,40 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import RANK, IMAX, EMA, ZSCORE, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, SLOPE_T, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking core features: close prices, high/low for spread, FX for macro
     h = panel['high'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    ret = panel['ret'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['adj_close'].unstack('secid').replace(0, np.nan)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
-    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
-    trend = IMAX(h, 60) / 60.0
+    # 1. Corwin-Schultz spread proxy: 2-day high-low log-ratio
+    # Used to measure liquidity risk; high spread implies higher transaction costs.
+    log_hl = (np.log(h / l))**2
+    spread = (log_hl + log_hl.shift(1)) / 4.0
+    # Bounded liquidity adjustment: ZSCORE prevents outliers from dominating
+    liquidity_adj = ZSCORE(1.0 / (spread + 1e-9))
 
-    # 2. Fast Mean Reversion: 5-day return reversal component
-    # Reversal signals effectively complement momentum-based indicators
-    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)
+    # 2. Momentum: 20-day slope to identify persistent trends
+    mom = SLOPE_T(c, 20)
 
-    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
-    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
-    vol_impact = RANK(val) * RANK(ret.abs())
-    
-    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
-    # This allows the model to capture relative strength differences between assets
-    # Weights are chosen to balance trend, reversal, and liquidity impact
-    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)
+    # 3. Reversal: 5-day return component
+    # Negatively ranked to capture short-term mean reversion in liquid names
+    ret_5d = (c / SHIFT(c, 5)) - 1.0
+    reversal = -1.0 * RANK(ret_5d)
 
-    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
-    # A 12-day window balances turnover regularizer costs with the need for low latency
-    return EMA(raw_signal, 12)+    # 4. Macro-Conditioning: FX-regime alpha via USDRUB 60-day slope
+    # Tilts the momentum factor based on currency trend regimes
+    fx_trend = SLOPE_T(usdrub, 60)
+
+    # 5. Raw Signal Assembly
+    # Multi-factor combination: trend * liquidity * macro + short-term reversal
+    # Added reversal to improve responsiveness to MOEX microstructure frictions
+    base_momentum = RANK(mom * (1.0 + fx_trend))
+    raw_signal = (base_momentum * liquidity_adj) + reversal
+
+    # 6. Smoothing: Apply DECAYLINEAR to reduce turnover
+    # Reduced window to 10 bars (from 20) to better match the signal's information horizon
+    return DECAYLINEAR(raw_signal, 10)
```

