# Фактор `74d25d46` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price components for signal construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Momentum: 22-day medium-term trend capture
    mom = (c / c.shift(22)) - 1.0
    
    # 2. Short-term Reversal: 5-day overreaction anomaly
    rev = -((c / c.shift(5)) - 1.0)

    # 3. New Mechanism: Overnight Gap Alpha
    # Measures the gap between close and open to capture overnight information flow
    gap = (o / c.shift(1)) - 1.0
    gap_signal = -gap

    # 4. Liquidity/Volume component: Log volume shock
    log_v = np.log(vol + 1e-9)
    vol_shock = ZSCORE(log_v - TS_MEAN(log_v, 20))

    # 5. Volatility Scaling: Faster decay-adjusted Parkinson range
    # Using DECAYLINEAR to track volatility regime with more responsiveness than simple rolling mean
    parkinson = (np.log(h / (l + 1e-9))**2)
    vol_scale = DECAYLINEAR(parkinson, 20) + 1e-6

    # 6. Integrated signal construction
    # Blending components with weights prioritizing momentum/gap signals
    raw_alpha = (mom * 0.35 + rev * 0.25 + gap_signal * 0.2 + vol_shock * 0.2)

    # 7. Smoothing and Normalization
    # Use DECAYLINEAR to suppress noise and control excessive signal churn
    smoothed = DECAYLINEAR(raw_alpha / vol_scale, 30)

    # 8. Cross-sectional rank output for long-only book
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9147 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0099 | она же до штрафа за оборот |
| `rank_ic` | +0.0206 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7164 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2150 | RankICIR на окне допуска |
| `sharpe_val` | +0.3625 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6198 | Calmar там же |
| `mdd_val` | +0.3226 | максимальная просадка там же |
| `b2_sharpe` | +0.5800 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0749 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0524 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.0715 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9876 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9899 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b93973d2`; explore=`d86b3c46`; inspirations=`1701fb4e`, `24f691f5`

## Why this mutation
The model preserves the momentum-reversal-volume core but introduces a new intraday gap mechanism and adjusts volatility scaling. By using a decay-based smoothing (DECAYLINEAR) instead of EMA, we aim to better balance signal freshness with the turnover costs identified as a major friction point in the parent lineage.

## Insights used
- Incorporating intraday gap behavior (open-to-close vs close-to-open) as a new mechanism.
- High factor_autocorr_raw (0.947) and signal_turnover_ann (53.7) imply excessive churning. Reduce EMA window or use DECAYLINEAR for smoother rank transitions to lower turnover costs.
- Parkinson range vol_scale in the denominator is currently fixed-roll (20). Consider using a faster or adaptive decay for volatility to better penalize erratic signals in high-vol regime shifts.

## Concrete changes from the parent
1. **Introduced an intraday gap alpha component based on the difference between the open price and the previous close, normalized.** — Intraday gaps capture overnight information diffusion, which is a structural anomaly distinct from daily price momentum, potentially improving alpha diversity and signal decay characteristics.
2. **Replaced EMA smoothing with a decay-linear filter and adapted volatility scaling.** — DECAYLINEAR reduces signal noise and churn compared to simple EMA, helping to address the high turnover identified in lineage stats while maintaining signal relevance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74d25d46` | 12 | evolved | +1.9147 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b93973d2.py
+++ child/74d25d46.py
@@ -1,39 +1,43 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN
-
+from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations; focus on price, volume, and volatility
+    # Core price components for signal construction
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Momentum: 22-day medium-term trend capture
+    mom = (c / c.shift(22)) - 1.0
     
-    # 1. Macro-Micro Momentum: Capture trend using multi-scale decay-linear windows
-    # Combining 20-day (tactical) and 60-day (structural) momentum to span information horizons
-    fast_momentum = DECAYLINEAR(c - c.shift(20), 20)
-    slow_momentum = DECAYLINEAR(c - c.shift(60), 60)
-    raw_signal = (fast_momentum + slow_momentum) / 2.0
-    
-    # 2. Risk-adjustment: Use Parkinson range volatility (log(H/L)^2) to filter signals
-    # Robustness against high-volatility spikes which often cause poor tail-performance
-    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
-    vol_adj_signal = raw_signal / (parkinson + 1e-6)
-    
-    # 3. Volume-flow interaction: Normalize signal by relative volume to weigh convictions
-    # Identifying abnormal volume helps filter out noise-driven price moves
-    avg_vol = TS_MEAN(v, 20)
-    rel_vol = v / (avg_vol + 1e-6)
-    signal_with_flow = vol_adj_signal * rel_vol
-    
-    # 4. Beta-neutralization: Use 252-day window for stable residual alpha extraction
-    # 252-day window prevents overfitting to transient market beta flips
-    beta = REGBETA(signal_with_flow, mkt, 252)
-    resid_signal = signal_with_flow - (beta.shift(1) * mkt)
-    
-    # 5. Final RANKing for consistent cross-sectional tail behavior
-    # RANK ensures we are neutral to absolute signal magnitudes, focusing on relative performance
-    return RANK(resid_signal)+    # 2. Short-term Reversal: 5-day overreaction anomaly
+    rev = -((c / c.shift(5)) - 1.0)
+
+    # 3. New Mechanism: Overnight Gap Alpha
+    # Measures the gap between close and open to capture overnight information flow
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = -gap
+
+    # 4. Liquidity/Volume component: Log volume shock
+    log_v = np.log(vol + 1e-9)
+    vol_shock = ZSCORE(log_v - TS_MEAN(log_v, 20))
+
+    # 5. Volatility Scaling: Faster decay-adjusted Parkinson range
+    # Using DECAYLINEAR to track volatility regime with more responsiveness than simple rolling mean
+    parkinson = (np.log(h / (l + 1e-9))**2)
+    vol_scale = DECAYLINEAR(parkinson, 20) + 1e-6
+
+    # 6. Integrated signal construction
+    # Blending components with weights prioritizing momentum/gap signals
+    raw_alpha = (mom * 0.35 + rev * 0.25 + gap_signal * 0.2 + vol_shock * 0.2)
+
+    # 7. Smoothing and Normalization
+    # Use DECAYLINEAR to suppress noise and control excessive signal churn
+    smoothed = DECAYLINEAR(raw_alpha / vol_scale, 30)
+
+    # 8. Cross-sectional rank output for long-only book
+    return RANK(smoothed)
```

