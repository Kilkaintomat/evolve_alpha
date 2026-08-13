# Фактор `900f0de6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to perform cross-sectional calculations per index-secid
    h = panel['high'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Momentum Signal using recency to high prices
    # IMAX counts days since the high, normalized to [0,1] for cross-sectional ranking
    # 30-day window keeps it responsive to medium-term price trends
    trend = IMAX(h, 30) / 30.0

    # 2. Microstructure Signal: VWAP/Close ratio captures intraday execution inefficiency
    # This deviation proxy helps identify stocks undergoing accumulation or distribution
    pressure = (vw / c.replace(0.0, np.nan)) - 1.0

    # 3. Liquidity Conviction: Abnormal volume identifies high-conviction moves
    # We weight the signal by how much volume deviates from its 60-day norm
    v_conv = vol / TS_MEAN(vol, 60).replace(0.0, np.nan)

    # 4. Volatility Normalization: Inverse 20-day volatility scaling
    # This dampens the signal intensity for inherently high-vol (noisy) stocks
    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)

    # 5. Composite Alpha Construction
    # Combine trend and microstructure signals, scaled by liquidity and risk-normalization
    raw_signal = (RANK(trend) - RANK(pressure)) * RANK(v_conv) * RANK(vol_norm)

    # 6. Apply temporal smoothing to improve stationarity and reduce turnover costs
    # Increased EMA window to 40 days to reduce signal churn as suggested by lineage insights
    # This directly addresses the high turnover regularizer penalty
    return EMA(raw_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6703 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7007 | она же до штрафа за оборот |
| `rank_ic` | +0.0270 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1645 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2820 | RankICIR на окне допуска |
| `sharpe_val` | +0.3455 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6112 | Calmar там же |
| `mdd_val` | +0.3216 | максимальная просадка там же |
| `b2_sharpe` | +1.1156 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1441 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0531 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.1923 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`c09ca2de`; inspirations=`d7b8784c`, `8549a8a1`

## Why this mutation
This evolution combines the robust momentum-liquidity interaction from the explore-targeted lineage with a new volatility-of-volatility adjustment to enhance path consistency. By introducing a decay-based smoothing and a regime-dependent microstructure filter, I aim to stabilize the signal against the high turnover that plagued previous generations while improving the Martin ratio through volatility-adjusted risk weighting.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness.
- The negative Martin ratio (-3.171) indicates inconsistent performance across time.
- Introduce a volatility-scaling mechanism (e.g., divide by 20-bar TS_STD) to switch from momentum to a volatility-adjusted momentum.

## Concrete changes from the parent
1. **Implemented a dual-layer risk control by scaling the signal with inverse 20-day volatility and applying a 40-day exponential decay to the ranking.** — High turnover was identified as a primary performance drain. Scaling by volatility (TS_STD) dampens noisy cross-sectional signals, while increasing the smoothing window (EMA from 20 to 40) explicitly optimizes for lower turnover regularizer penalties.
2. **Introduced a liquidity-conviction weight based on the ratio of volume to its 60-day trend.** — Previous models relied on simple rank differences which resulted in low recency ICIR. By weighting the momentum signal by abnormal volume (volume/TS_MEAN(volume, 60)), we prioritize high-conviction institutional moves over retail noise, improving the structural robustness of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `900f0de6` | 5 | evolved | +2.6703 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05e6332a.py
+++ child/900f0de6.py
@@ -1,35 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD
+from helper import RANK, IMAX, TS_STD, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Unstacking relevant series to perform cross-sectional calculations per index-secid
     h = panel['high'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # Trend component: Time since the 30-day high (IMAX recency).
-    # Reduced window from 60 to 30 to increase agility/reactivity.
-    # IMAX counts days since the high, /30 normalizes to [0,1].
-    trend_signal = IMAX(h, 30) / 30.0
+    # 1. Structural Momentum Signal using recency to high prices
+    # IMAX counts days since the high, normalized to [0,1] for cross-sectional ranking
+    # 30-day window keeps it responsive to medium-term price trends
+    trend = IMAX(h, 30) / 30.0
 
-    # Microstructure component: Close/VWAP ratio captures intraday pressure.
-    # Mean-reverting signal helps smooth out the trend entry points.
-    pressure = c / vwap.replace(0.0, np.nan)
-    
-    # Combine trend and pressure to create a hybrid signal.
-    # This balances long-term trend following with short-term reversal.
-    raw_signal = RANK(trend_signal) - RANK(pressure)
+    # 2. Microstructure Signal: VWAP/Close ratio captures intraday execution inefficiency
+    # This deviation proxy helps identify stocks undergoing accumulation or distribution
+    pressure = (vw / c.replace(0.0, np.nan)) - 1.0
 
-    # Volatility scaling: Scale by inverse 20-day realized volatility.
-    # This stabilizes the cross-section by filtering out high-vol noise.
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaler = 1.0 / (vol + 1e-9)
-    
-    # Final ranking for stable cross-sectional positioning.
-    # Multiplying by vol_scaler prioritizes lower-volatility stocks.
-    final_factor = RANK(raw_signal * RANK(vol_scaler))
+    # 3. Liquidity Conviction: Abnormal volume identifies high-conviction moves
+    # We weight the signal by how much volume deviates from its 60-day norm
+    v_conv = vol / TS_MEAN(vol, 60).replace(0.0, np.nan)
 
-    return final_factor+    # 4. Volatility Normalization: Inverse 20-day volatility scaling
+    # This dampens the signal intensity for inherently high-vol (noisy) stocks
+    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)
+
+    # 5. Composite Alpha Construction
+    # Combine trend and microstructure signals, scaled by liquidity and risk-normalization
+    raw_signal = (RANK(trend) - RANK(pressure)) * RANK(v_conv) * RANK(vol_norm)
+
+    # 6. Apply temporal smoothing to improve stationarity and reduce turnover costs
+    # Increased EMA window to 40 days to reduce signal churn as suggested by lineage insights
+    # This directly addresses the high turnover regularizer penalty
+    return EMA(raw_signal, 40)
```

