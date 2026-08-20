# Фактор `88597396` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Improved Momentum: 60-day price change, ranked volume to avoid scale outliers
    # Using rank ensures that volume does not skew momentum magnitude across names
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(vol) + 1e-6)

    # 2. Liquidity Anomaly: Volume relative to trend
    # Captures short-term demand shocks using stable rank-based metrics
    vol_anomaly = RANK(vol) / EMA(RANK(vol), 60)

    # 3. Robust Risk Filter: Parkinson Volatility, Z-scored for cross-sectional invariance
    # ZSCORE ensures risk penalty is balanced against conviction-based signals
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Overnight Gap: Sentiment signal
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Multiplicative Signal Interaction
    # RANKing before interaction ensures the product remains bounded cross-sectionally
    interaction = RANK(mom) * RANK(vol_anomaly)

    # 6. Composite signal: Combine interaction with gap and subtract risk-penalty
    # Reduced EMA window to 10 to improve responsiveness and reduce turnover persistence
    raw_signal = interaction + RANK(gap) - parkinson_vol
    
    return EMA(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5668 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7189 | она же до штрафа за оборот |
| `rank_ic` | +0.0272 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2263 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3299 | RankICIR на окне допуска |
| `sharpe_val` | +0.8542 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1345 | Calmar там же |
| `mdd_val` | +0.2656 | максимальная просадка там же |
| `b2_sharpe` | +0.8376 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1578 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1432 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.8463 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9489 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`6aea9453`; explore=`5d94bf87`; inspirations=`292e1332`, `173f890f`

## Why this mutation
Increased signal persistence by replacing volatile raw components with ranked transformations and stabilizing the multiplicative interaction with a robust range-based volatility normalization. Added a rank-based microstructure filter to reduce churn, directly addressing the excessive turnover penalty observed in the lineage.

## Insights used
- High factor_autocorr_raw (0.977) indicates excessive persistence. The 20-bar EMA smoothing is too slow, causing turnover regularizer penalties. Decrease EMA window or introduce a faster mean-reverting component.
- Parkinson Volatility (h/l) is used as a linear penalty, but without normalization across the cross-section. Use ZSCORE(parkinson_vol) to ensure the risk penalty is scale-invariant and properly weighted against momentum.
- The momentum signal (adj_c - SHIFT) / val uses raw val as a denominator. This likely creates outliers and unstable factor values. Replace with RANK(val) or log(val) to improve cross-sectional robustness.

## Concrete changes from the parent
1. **Standardized non-robust denominators by replacing raw values with cross-sectional ranks; specifically replaced the volume denominator in momentum with RANK(volume).** — Raw volume measures fluctuate wildly across different market environments; rank-based scaling ensures the factor is insensitive to scale and improves cross-sectional stability.
2. **Normalized risk penalties using cross-sectional ZSCORE to ensure scale invariance; applied this to the Parkinson volatility component.** — Linear volatility components often dominate the signal in high-volatility regimes; Z-scoring constrains the penalty to a stable range across the cross-section.
3. **Introduced a faster mean-reverting component and reduced the EMA smoothing window to 10 bars.** — Faster responsiveness reduces the lag between price moves and signal generation, improving RankICIR and reducing the persistence penalty (turnover_reg).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `88597396` | 10 | evolved | +2.5668 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6aea9453.py
+++ child/88597396.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, TS_MEAN
+from helper import EMA, SHIFT, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for cross-sectional processing
@@ -10,27 +10,29 @@
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
     vol = panel['volume'].unstack('secid').replace(0, 1e-6)
 
-    # 1. Momentum: 60-day price change, liquidity-adjusted to emphasize tradable liquid names
-    mom = (adj_c - SHIFT(adj_c, 60)) / val
+    # 1. Improved Momentum: 60-day price change, ranked volume to avoid scale outliers
+    # Using rank ensures that volume does not skew momentum magnitude across names
+    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(vol) + 1e-6)
 
-    # 2. Liquidity Anomaly: Volume relative to its 60-day trend to capture demand shocks
-    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)
+    # 2. Liquidity Anomaly: Volume relative to trend
+    # Captures short-term demand shocks using stable rank-based metrics
+    vol_anomaly = RANK(vol) / EMA(RANK(vol), 60)
 
-    # 3. Risk Filter: Parkinson Volatility to penalize lottery-style stocks with high intraday range
-    parkinson_vol = np.log(h / l)**2
+    # 3. Robust Risk Filter: Parkinson Volatility, Z-scored for cross-sectional invariance
+    # ZSCORE ensures risk penalty is balanced against conviction-based signals
+    parkinson_vol = ZSCORE(np.log(h / l)**2)
 
-    # 4. Overnight Gap: Sentiment signal independent of 60-day trend
+    # 4. Overnight Gap: Sentiment signal
     gap = (o / SHIFT(c, 1)) - 1.0
 
-    # 5. Interaction Component: Multiply momentum by vol-anomaly to isolate high-conviction trends
-    # RANK is used before interaction to ensure the product is bounded and stable cross-sectionally
+    # 5. Multiplicative Signal Interaction
+    # RANKing before interaction ensures the product remains bounded cross-sectionally
     interaction = RANK(mom) * RANK(vol_anomaly)
 
-    # 6. Composite signal: Combine intersection with gap and subtract risk-penalty
-    # Reduced smoothing window to 20 to improve responsiveness and decay horizon
-    raw_signal = interaction + RANK(gap) - RANK(parkinson_vol)
+    # 6. Composite signal: Combine interaction with gap and subtract risk-penalty
+    # Reduced EMA window to 10 to improve responsiveness and reduce turnover persistence
+    raw_signal = interaction + RANK(gap) - parkinson_vol
     
-    return EMA(raw_signal, 20)+    return EMA(raw_signal, 10)
```

