# Фактор `9b85088f` — эксперимент exp_25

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
from helper import SHIFT, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Microstructure: Price divergence relative to VWAP
    # Measures liquidity-driven pressure; normalized by price to scale across assets
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Lead-Lag: Interaction with lagged market return
    # Captures predictive residuals by seeing how assets react to index shifts
    lagged_mkt = SHIFT(mkt_ret, 1)
    lead_lag_factor = price_pressure.multiply(lagged_mkt, axis=0)
    
    # 3. Liquidity Filter: Use 60-bar rolling turnover to ensure stability
    # Prevents illiquid names from introducing noise into the ranking
    liq_filter = 1.0 / (1.0 + value.rolling(60).mean())
    
    # 4. Combine signals and apply smoothing to lower turnover
    # A 45-bar decay window balances responsiveness with T+1 execution costs
    raw_signal = lead_lag_factor * liq_filter
    smoothed_alpha = DECAYLINEAR(raw_signal, 45)
    
    # 5. Volatility Normalization: Target structural risk regimes
    # 60-bar window provides robust volatility estimation
    vol_scale = TS_STD(smoothed_alpha, 60) + 1e-9
    factor_final = smoothed_alpha / vol_scale
    
    # 6. Return RANK to satisfy long-only cross-sectional book constraints
    return RANK(factor_final)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4431 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3410 | она же до штрафа за оборот |
| `rank_ic` | +0.0040 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8313 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1147 | RankICIR на окне допуска |
| `sharpe_val` | +0.5967 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8325 | Calmar там же |
| `mdd_val` | +0.3266 | максимальная просадка там же |
| `b2_sharpe` | +0.4811 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0640 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0322 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.8433 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9480 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9699 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`385deddd`; explore=`3950e125`; inspirations=`8253c0c7`, `10409305`

## Why this mutation
I am introducing a hybrid mechanism that combines the robust volume-weighted price momentum from the high-fitness parent with the liquidity-aware macro-conditioning concepts identified as beneficial from recent exploration. By utilizing a longer smoothing window (45 bars), I mitigate the high-turnover failure identified in the exploration lineage while maintaining the predictive power of price-VWAP deviations.

## Insights used
- The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (90.2). Increase DECAYLINEAR to 40-60 bars to capture persistent microstructure trends and reduce costs.
- Current price-pressure (C-VWAP) is a strong candidate for a lead-lag mechanism by interacting it with LAGGED market returns, improving beta-residual predictive power.
- Signal turnover (26.1) is high compared to the 10x target. Increase the window of DECAYLINEAR or add a shrinkage factor to price-volume momentum to lower churn.

## Concrete changes from the parent
1. **Integrated a lead-lag interaction between market-residual price pressure and lagged market returns to enhance beta-neutral predictive power.** — By multiplying price divergence with the previous day's market move, the factor accounts for lead-lag effects between specific assets and the index, which improves the residual return prediction captured by the B2 book.
2. **Increased the DECAYLINEAR smoothing window to 45 bars and incorporated a 60-bar liquidity filter.** — Increasing the memory of the signal reduces churn and turnover costs, directly addressing the high turnover observed in previous iterations. The 60-bar liquidity horizon ensures the factor only operates in stable regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9b85088f` | 16 | evolved | -1.4431 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/385deddd.py
+++ child/9b85088f.py
@@ -1,27 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR
+from helper import SHIFT, RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close prices and volume/turnover data for microstructure analysis
+    # Unpack core data for factor calculation
     c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
     
-    # Calculate volume-weighted momentum to capture liquidity-driven alpha
-    # Using a 20-bar window for momentum computation
-    momentum = c - SHIFT(c, 20)
-    volume_flow = v * momentum
+    # 1. Microstructure: Price divergence relative to VWAP
+    # Measures liquidity-driven pressure; normalized by price to scale across assets
+    price_pressure = (c - vwap) / (c + 1e-9)
     
-    # Smooth the flow using DECAYLINEAR to lower churn/turnover costs
-    # This stabilizes the factor ranking over time
-    smoothed_flow = DECAYLINEAR(volume_flow, 20)
+    # 2. Lead-Lag: Interaction with lagged market return
+    # Captures predictive residuals by seeing how assets react to index shifts
+    lagged_mkt = SHIFT(mkt_ret, 1)
+    lead_lag_factor = price_pressure.multiply(lagged_mkt, axis=0)
     
-    # Normalize by 60-bar trailing volatility to target structural risk regimes
-    # 60 days is more robust to local noise than 20 days
-    vol_scale = TS_STD(smoothed_flow, 60) + 1e-9
-    factor_raw = smoothed_flow / vol_scale
+    # 3. Liquidity Filter: Use 60-bar rolling turnover to ensure stability
+    # Prevents illiquid names from introducing noise into the ranking
+    liq_filter = 1.0 / (1.0 + value.rolling(60).mean())
     
-    # Apply cross-sectional ZSCORE to stabilize ranks
-    # This prevents extreme outliers from dominating the selection pool
-    return ZSCORE(factor_raw)+    # 4. Combine signals and apply smoothing to lower turnover
+    # A 45-bar decay window balances responsiveness with T+1 execution costs
+    raw_signal = lead_lag_factor * liq_filter
+    smoothed_alpha = DECAYLINEAR(raw_signal, 45)
+    
+    # 5. Volatility Normalization: Target structural risk regimes
+    # 60-bar window provides robust volatility estimation
+    vol_scale = TS_STD(smoothed_alpha, 60) + 1e-9
+    factor_final = smoothed_alpha / vol_scale
+    
+    # 6. Return RANK to satisfy long-only cross-sectional book constraints
+    return RANK(factor_final)
```

