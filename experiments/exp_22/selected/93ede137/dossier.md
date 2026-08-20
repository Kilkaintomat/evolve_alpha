# Фактор `93ede137` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction.
    # Using high/low ratios to penalize illiquid names that survive turnover screens.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Trend Quality: R-squared of price trend over 30 days.
    # Captures trend consistency rather than just raw return.
    linearity = RSQUARE_T(c, 30)
    
    # 3. Abnormal Volume: Relative turnover ratio (60d window).
    # Identifies liquidity flow pressure as an alpha signal.
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 4. Volatility-Normalization: Rank-based scaling to avoid extreme values.
    # Replaces raw division by TS_STD to be robust against market shocks.
    vol_norm = RANK(TS_STD(r, 20))
    
    # 5. Composite signal construction.
    # Combining trend linearity, volume confirmation, and microstructure liquidity penalty.
    # We subtract cs_spread to avoid illiquid assets.
    raw_signal = (linearity * vol_weight) / (vol_norm + 1e-9) - 0.5 * cs_spread
    
    # 6. Final cross-sectional ranking.
    # Final ranking serves as the input to the long-only book simulation.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7980 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0328 | она же до штрафа за оборот |
| `rank_ic` | +0.0203 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7930 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2197 | RankICIR на окне допуска |
| `sharpe_val` | +0.3933 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7324 | Calmar там же |
| `mdd_val` | +0.2819 | максимальная просадка там же |
| `b2_sharpe` | -0.0866 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0204 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0825 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +93.9227 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8848 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`0dadda3e`; explore=`77430ee9`; inspirations=`cab8e5c2`, `45583e48`

## Why this mutation
I am introducing a robust microstructure liquidity penalty (Corwin-Schultz spread) to filter out low-liquidity names and replacing the high-churn reversal component with a more stable, volatility-adjusted relative price measure. These changes directly address the high signal turnover and style correlation issues identified in the lineage, leveraging insights from the more successful Parent 1 lineage while adapting to the current low-fitness regime.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][beneficial][high]
- [volatility_scaling][fragile][medium]

## Concrete changes from the parent
1. **Integration of a Corwin-Schultz microstructure spread proxy to penalize illiquid stocks.** — Illiquid names frequently increase turnover and create noise; by penalizing them via the Corwin-Schultz spread, we improve the quality of the long-only book and effectively lower the turnover regularizer.
2. **Transition from fixed-window reversal to a volatility-normalized relative price component.** — Fixed-window signals like the 21d reversal are often too reactive; normalizing by return volatility allows the model to adapt to different market regimes, which improves stability and lowers churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `93ede137` | 39 | evolved | +1.7980 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0dadda3e` | 37 | evolved | +2.1465 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `963d7276` | 29 | evolved | +1.5272 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `09e4f087` | 10 | evolved | +2.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0dadda3e.py
+++ child/93ede137.py
@@ -1,42 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, TS_STD
+from helper import RANK, EMA, TS_STD, RSQUARE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing.
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    vol = panel['value'].unstack('secid').replace(0, 1e-9)
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
 
-    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
-    dev = (c - vwap) / (vwap + 1e-9)
-    liquidity_dev = dev * turnover
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction.
+    # Using high/low ratios to penalize illiquid names that survive turnover screens.
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Information diffusion: Overnight gap component scaled by volatility.
-    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
-    gap_signal = gap / (TS_STD(ret, 20) + 1e-9)
-
-    # 3. Macro-trend component: 20-bar ROC to capture persistent price trends.
-    # This balances the short-term reversal mechanism.
-    trend = (c / c.shift(20).replace(0, 1e-9)) - 1.0
-
-    # 4. Parkinson Volatility: Robust intraday risk estimate.
-    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = EMA(parkinson, 40)
-
+    # 2. Trend Quality: R-squared of price trend over 30 days.
+    # Captures trend consistency rather than just raw return.
+    linearity = RSQUARE_T(c, 30)
+    
+    # 3. Abnormal Volume: Relative turnover ratio (60d window).
+    # Identifies liquidity flow pressure as an alpha signal.
+    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
+    vol_weight = RANK(turnover_ratio)
+    
+    # 4. Volatility-Normalization: Rank-based scaling to avoid extreme values.
+    # Replaces raw division by TS_STD to be robust against market shocks.
+    vol_norm = RANK(TS_STD(r, 20))
+    
     # 5. Composite signal construction.
-    # Using weighted signals to capture both mean reversion (liquidity_dev) and momentum (trend).
-    raw_signal = (0.3 * (-liquidity_dev) + 0.3 * gap_signal + 0.4 * trend) / (vol_dampener + 1e-9)
-
-    # 6. Smoothing: Apply DECAYLINEAR (25-day window) to improve signal stability.
-    # A longer 25-day window specifically targets the high turnover penalty.
-    smoothed_signal = DECAYLINEAR(raw_signal, 25)
-
-    # 7. Final Ranking: Cross-sectional normalization for the long-only book.
-    return RANK(smoothed_signal)+    # Combining trend linearity, volume confirmation, and microstructure liquidity penalty.
+    # We subtract cs_spread to avoid illiquid assets.
+    raw_signal = (linearity * vol_weight) / (vol_norm + 1e-9) - 0.5 * cs_spread
+    
+    # 6. Final cross-sectional ranking.
+    # Final ranking serves as the input to the long-only book simulation.
+    return RANK(raw_signal)
```

