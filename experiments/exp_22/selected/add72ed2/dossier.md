# Фактор `add72ed2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Overnight Gap with Regime Conditioning (Persistence)
    # Check if the gap aligns with the market regime to filter structural alpha
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_persistence = TS_CORR(gap, mkt, 20)
    gap_signal = gap * gap_persistence

    # 3. Microstructure: Normalized Parkinson volatility
    # Captured as ZSCORE to keep the signal within a standard range
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
    # This captures potential FX sensitivity in the broader Russian market
    macro_trend = SLOPE_T(usdrub, 22)

    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
    # Each component is ranked independently to prevent outlier dominance
    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
    
    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
    tilted_signal = raw_signal * RANK(macro_trend)

    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
    # Reducing the window helps capture alpha faster while limiting excessive churn
    return EMA(tilted_signal, 4)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2959 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5321 | она же до штрафа за оборот |
| `rank_ic` | +0.0253 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8369 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3123 | RankICIR на окне допуска |
| `sharpe_val` | +0.9697 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1059 | Calmar там же |
| `mdd_val` | +0.3056 | максимальная просадка там же |
| `b2_sharpe` | +2.1189 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3805 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1240 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.5096 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8972 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`8935bbd7`; explore=`df0306e1`; inspirations=`d000a747`, `962a7851`

## Why this mutation
The factor incorporates a regime-dependent gap persistence filter (TS_CORR) and a macro-trend interaction (USDRUB) to reduce style crowding, while harmonizing inputs to RANK to avoid cross-sectional outlier dominance. EMA smoothing is tightened to 4 bars to balance responsiveness with turnover reduction, directly addressing the high-turnover failure mode observed in recent generations.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.967) indicates an overly slow ranking, causing high turnover (50.0). Reduce EMA smoothing window from 10 to 3-5 to increase responsiveness and reduce lag.
- [mechanism_discovery][beneficial][high]: Overnight gap is a strong signaller. Introduce a 'gap persistence' metric using TS_CORR(gap, mkt_ret, 20) to condition the gap signal on market regime.
- [mechanism_discovery][beneficial][medium]: Introduce a macro-tilt: multiply the composite signal by the recent 22-day trend of USDRUB (or BRENT) to capture macro-regime dependency in the cross-section.

## Concrete changes from the parent
1. **Implemented a regime-conditioned signal interaction where the overnight gap is filtered by its rolling correlation with market returns.** — Conditioning the gap signal on market regime (TS_CORR) filters out noise and ensures the alpha is robust to broader market movements, improving signal quality.
2. **Added a macro-regime tilt by interacting the composite signal with the 22-day slope of the USDRUB exchange rate.** — Macro-interaction helps capture structural regime shifts in the MOEX market, reducing reliance on pure price momentum and improving style diversification.
3. **Harmonized all composite components into a unified RANK space and tightened the output EMA smoothing window to 4 bars.** — This reduces cross-sectional outlier sensitivity while increasing signal responsiveness, aiming to lower the turnover regularizer penalty through faster, more stable ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8935bbd7.py
+++ child/add72ed2.py
@@ -1,37 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, ZSCORE
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive data for signal construction
+    # Unstack data for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid').replace(0, 1e-6)
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    mkt = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Momentum: 60-day price change, liquidity-adjusted using RANK to avoid outliers
-    # Using 1/RANK(val) ensures that liquid stocks are not penalized by raw value scaling
+    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
     mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
 
-    # 2. Liquidity Anomaly: Volume relative to its 60-day trend
-    # Captured as a ratio to identify sudden shocks in demand
-    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)
+    # 2. Overnight Gap with Regime Conditioning (Persistence)
+    # Check if the gap aligns with the market regime to filter structural alpha
+    gap = (o / SHIFT(c, 1)) - 1.0
+    gap_persistence = TS_CORR(gap, mkt, 20)
+    gap_signal = gap * gap_persistence
 
-    # 3. Risk Filter: ZSCORE-normalized Parkinson volatility
-    # Ensures scale-invariance and consistent cross-sectional risk weighting
+    # 3. Microstructure: Normalized Parkinson volatility
+    # Captured as ZSCORE to keep the signal within a standard range
     parkinson_vol = ZSCORE(np.log(h / l)**2)
 
-    # 4. Overnight Gap: Sentiment signal to capture idiosyncratic overnight returns
-    gap = (o / SHIFT(c, 1)) - 1.0
+    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
+    # This captures potential FX sensitivity in the broader Russian market
+    macro_trend = SLOPE_T(usdrub, 22)
 
-    # 5. Composite signal: Combine components using rank-based interaction
-    # This balances momentum, liquidity demand, and overnight dynamics, penalizing high-risk volatility
-    raw_signal = RANK(mom) + RANK(vol_anomaly) + RANK(gap) - RANK(parkinson_vol)
+    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
+    # Each component is ranked independently to prevent outlier dominance
+    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
     
-    # 6. Apply tighter smoothing (10-bar EMA) to reduce decay lag and turnover
-    # Shorter window improves responsiveness to short-term market regimes
-    return EMA(raw_signal, 10)+    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
+    tilted_signal = raw_signal * RANK(macro_trend)
+
+    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
+    # Reducing the window helps capture alpha faster while limiting excessive churn
+    return EMA(tilted_signal, 4)
```

