# Фактор `ca8c4f17` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')

    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
    trend = IMAX(h, 60) / 60.0

    # 2. Fast Mean Reversion: 5-day return reversal component
    # Reversal signals effectively complement momentum-based indicators
    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)

    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
    vol_impact = RANK(val) * RANK(ret.abs())
    
    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
    # This allows the model to capture relative strength differences between assets
    # Weights are chosen to balance trend, reversal, and liquidity impact
    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)

    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
    # A 12-day window balances turnover regularizer costs with the need for low latency
    return EMA(raw_signal, 12)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5459 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6251 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4245 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2060 | RankICIR на окне допуска |
| `sharpe_val` | +0.8376 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0831 | Calmar там же |
| `mdd_val` | +0.2924 | максимальная просадка там же |
| `b2_sharpe` | +0.1547 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0157 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0492 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.6823 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9815 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`2637fe20`; explore=`ae30a5f4`; inspirations=`900f0de6`, `e226bb7c`

## Why this mutation
The factor is currently too sluggish (high autocorrelation) and styles-crowded. I am introducing a fast mean-reversion component (5-day reversal) to counter the slow 60-day trend, and replacing the noisy Amihud proxy with a rank-based volume-price interplay to improve signal quality.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is extremely high at 0.994, indicating excessive smoothing. Reduce the EMA window from 40 to 10-15 to increase signal responsiveness and improve rank_ic.
- [turnover_optimization][beneficial][low]: The ranking uses a linear combination of three ranked signals. Replace with a Z-scored weighted sum to allow for signal variance differences and potentially improve the RankICIR.
- [strategy_mutation][harmful][medium]: The 20-day momentum window is standard and saturated. Shift to a 60-day or 90-day window combined with a 5-day reversal term to capture both slow trend and fast mean-reversion.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 40 to 12 bars to increase signal responsiveness to recent return shifts.** — High autocorrelation (0.994) indicates the signal is too sluggish; a shorter EMA window allows the factor to capture alpha decay more effectively, improving RankIC.
2. **Integrated a 5-day reversal component alongside the 60-day IMAX trend signal to capture both mean reversion and trend persistence.** — Combining signals with different time horizons diversifies the alpha source and helps break the correlation with pure momentum strategies.
3. **Replaced linear RANK summation with Z-scored weighted components.** — Z-scoring preserves the magnitude of signal strength differences between assets, which allows the model to distinguish between high-conviction and low-conviction signals more effectively than purely ordinal ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ca8c4f17` | 7 | evolved | +1.5459 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2637fe20.py
+++ child/ca8c4f17.py
@@ -1,32 +1,32 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, SHIFT, TS_STD
+from helper import RANK, IMAX, EMA, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant data for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional processing
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    c = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
+    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
+    trend = IMAX(h, 60) / 60.0
+
+    # 2. Fast Mean Reversion: 5-day return reversal component
+    # Reversal signals effectively complement momentum-based indicators
+    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)
+
+    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
+    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
+    vol_impact = RANK(val) * RANK(ret.abs())
     
-    # 1. Momentum: 20-day return to capture persistence, using RANK to handle scaling
-    mom = (adj_c - SHIFT(adj_c, 20)) / SHIFT(adj_c, 20)
-    
-    # 2. Parkinson Volatility: Intraday range as a measure of structural noise
-    # Using log of ratio to standardize volatility across the cross-section
-    parkinson = np.log((h / l) + 1e-6)
-    
-    # 3. Liquidity: Log-normalized volume to mitigate discrete shocks
-    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 20)
-    
-    # 4. Construct composite signal using cross-sectional RANK to enforce robustness
-    # We combine momentum and liquidity while penalizing high Parkinson volatility
-    # This enforces a low-volatility bias which historically performs well on MOEX
-    raw_signal = RANK(mom) + RANK(norm_vol) - RANK(parkinson)
-    
-    # 5. Apply 40-day EMA smoothing to reduce signal churn and turnover regularizer impact
-    # A longer window is chosen to specifically lower factor_autocorr_raw below 0.95
-    smoothed_factor = EMA(raw_signal, 40)
-    
-    return smoothed_factor+    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
+    # This allows the model to capture relative strength differences between assets
+    # Weights are chosen to balance trend, reversal, and liquidity impact
+    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)
+
+    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
+    # A 12-day window balances turnover regularizer costs with the need for low latency
+    return EMA(raw_signal, 12)
```

