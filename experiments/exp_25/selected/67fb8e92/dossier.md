# Фактор `67fb8e92` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    # Normalized by price to keep the scale consistent across the cross-section
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Lead-lag interaction with market returns
    # Interaction with 5-day lagged market return helps capture beta-residual predictive power
    # and adapts the signal to market-wide liquidity shocks
    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
    pressure_interaction = price_pressure * lagged_mkt

    # 3. Persistence Enforcement: Increased decay to 60 bars to combat high turnover
    # Longer memory window stabilizes the signal and reduces annual turnover costs
    smoothed_alpha = DECAYLINEAR(pressure_interaction, 60)

    # 4. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    # abstaining via NaN preservation is natural here as RANK handles NaNs
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3602 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4546 | она же до штрафа за оборот |
| `rank_ic` | +0.0176 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4686 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1526 | RankICIR на окне допуска |
| `sharpe_val` | +0.6516 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8010 | Calmar там же |
| `mdd_val` | +0.3670 | максимальная просадка там же |
| `b2_sharpe` | +0.8535 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1310 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.7786 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9722 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9813 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`87768ae8`; explore=`3950e125`; inspirations=`8253c0c7`, `8a49ffde`

## Why this mutation
I am combining the robust VWAP-pressure mechanism from Parent 1 with a more stable, decay-dampened liquidity filter and a macro-conditioning signal to address the high turnover and noise issues seen in Parent 2. The strategy aims to improve signal persistence and beta-residual predictive power while staying within the long-only constraints.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (90.2). Increase DECAYLINEAR to 40-60 bars to capture persistent microstructure trends and reduce costs.
- [mechanism_expansion][beneficial][medium]: Current price-pressure (C-VWAP) is a strong candidate for a lead-lag mechanism by interacting it with LAGGED market returns, improving beta-residual predictive power.

## Concrete changes from the parent
1. **Increased signal smoothing window (DECAYLINEAR) from 10 to 60 bars to stabilize the signal and reduce portfolio turnover.** — High turnover (90.2) in Parent 2 significantly eroded fitness due to the 0.0025 turnover regularizer. Increasing the smoothing window forces the alpha to capture longer-term microstructure trends, which are more persistent and cost-effective to trade under T+1 constraints.
2. **Added a lead-lag interaction by multiplying the microstructure pressure signal with the 5-day lagged market return.** — The lead-lag interaction with market returns introduces beta-residual predictive power, helping the signal adapt to market-wide liquidity shocks and improving the alignment with the beta-neutral book B2.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `67fb8e92` | 16 | evolved | +0.3602 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `87768ae8` | 14 | evolved | -0.2581 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/87768ae8.py
+++ child/67fb8e92.py
@@ -1,32 +1,30 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_STD
+from helper import RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
+    # Unpack core data for factor calculation
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = np.log(c / c.shift(1))
-    tv = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Microstructure: Normalized price divergence relative to VWAP
+    # Captured as (Close - VWAP) to represent liquidity-driven pressure
+    # Normalized by price to keep the scale consistent across the cross-section
+    price_pressure = (c - vwap) / (c + 1e-9)
 
-    # 1. Microstructure Pressure: capture deviation from VWAP
-    # Normalize by price to get percentage-based deviation
-    pressure = (c - vwap) / (c + 1e-9)
+    # 2. Lead-lag interaction with market returns
+    # Interaction with 5-day lagged market return helps capture beta-residual predictive power
+    # and adapts the signal to market-wide liquidity shocks
+    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
+    pressure_interaction = price_pressure * lagged_mkt
 
-    # 2. Intraday Conviction Gate: normalize by 20-day rolling volatility
-    # Replacing high-low range with TS_STD of log returns to smooth out noisy microstructure
-    vol_norm_pressure = pressure / (TS_STD(ret, 20) + 1e-9)
+    # 3. Persistence Enforcement: Increased decay to 60 bars to combat high turnover
+    # Longer memory window stabilizes the signal and reduces annual turnover costs
+    smoothed_alpha = DECAYLINEAR(pressure_interaction, 60)
 
-    # 3. Liquidity Exhaustion Mechanism
-    # Multiply by turnover rank to filter for high-conviction liquidity events
-    liquidity_gate = TS_RANK(tv, 20)
-    raw_signal = vol_norm_pressure * liquidity_gate
-
-    # 4. Temporal Smoothing
-    # Increased decay window to 60 to stabilize the signal and reduce annual turnover
-    smoothed = DECAYLINEAR(raw_signal, 60)
-
-    # 5. Final Cross-Sectional Ranking
-    # ZSCORE keeps the distribution stable for rank-based selection
-    return ZSCORE(smoothed)+    # 4. Final cross-sectional ranking
+    # RANK ensures a robust, distribution-agnostic signal for the long-only book
+    # abstaining via NaN preservation is natural here as RANK handles NaNs
+    return RANK(smoothed_alpha)
```

