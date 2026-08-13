# Фактор `f0c98ef8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary data fields for microstructure and momentum
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-to-Close deviation
    # Measures intraday price pressure; divergence from VWAP signals mean-reversion or accumulation
    vwap_div = (adj_c - vwap) / (vwap + 1e-9)
    
    # 2. Volatility-Adjusted Momentum
    # Momentum smoothed with EMA, then scaled by trailing volatility to stabilize the signal
    # Reduces sensitivity to regime-specific volatility shocks
    vol_adj_mom = EMA(ret, 20) / (TS_STD(ret, 20) + 1e-9)
    
    # 3. Combine microstructure and momentum components
    # Using rank-based interaction to ensure cross-sectional robustness
    # The factor combines relative price strength with intraday VWAP pressure
    raw_signal = RANK(vol_adj_mom) + RANK(vwap_div)
    
    # 4. Smoothing for Turnover Control
    # DECAYLINEAR (20-day) reduces churn and aligns with informational persistence
    # This keeps turnover lower than the 29.4 signal_turnover_ann observed in the parent
    return DECAYLINEAR(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7918 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8355 | она же до штрафа за оборот |
| `rank_ic` | +0.0284 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2337 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3097 | RankICIR на окне допуска |
| `sharpe_val` | +1.1913 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5195 | Calmar там же |
| `mdd_val` | +0.2645 | максимальная просадка там же |
| `b2_sharpe` | +2.0830 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4080 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0909 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.5102 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9962 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`15279d1a`; explore=`33ce39df`; inspirations=`50543880`, `d494d245`

## Why this mutation
I am replacing the noisy macro-trend and high-turnover EMA approach with a VWAP-divergence mechanism and a volatility-adjusted momentum signal. This preserves the structural depth of the parent while addressing the identified weaknesses of noise sensitivity and style overlap.

## Insights used
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][fragile][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced the USDRUB macro-trend with a VWAP-to-close deviation signal.** — VWAP-to-close divergence is a robust microstructure indicator of intraday pressure, providing cleaner signal information than the noisy USDRUB macro-regime filter.
2. **Implemented volatility-adjustment for momentum using a rolling standard deviation.** — Scaling momentum by trailing volatility (TS_STD) stabilizes the signal during high-volatility regimes, directly addressing the Martin_recency instability issues.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f0c98ef8` | 4 | evolved | +2.7918 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `15279d1a` | 3 | evolved | +2.0580 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/15279d1a.py
+++ child/f0c98ef8.py
@@ -1,34 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE, CORR
-from seed_pools.ops import SLOPE_T
+import numpy as np
+from helper import EMA, RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Use adj_close to avoid artifacting from dividends/splits
+    # Extract necessary data fields for microstructure and momentum
     adj_c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # 1. Momentum: 20-day slope of adjusted price to capture persistence
-    mom = SLOPE_T(adj_c, 20)
+    # 1. Microstructure: VWAP-to-Close deviation
+    # Measures intraday price pressure; divergence from VWAP signals mean-reversion or accumulation
+    vwap_div = (adj_c - vwap) / (vwap + 1e-9)
     
-    # 2. Abnormal Volume Conviction: Current volume relative to 60-day median
-    # High conviction momentum should be supported by abnormal trading activity
-    avg_vol = TS_MEAN(val, 60)
-    abnormal_vol = val / (avg_vol + 1e-9)
+    # 2. Volatility-Adjusted Momentum
+    # Momentum smoothed with EMA, then scaled by trailing volatility to stabilize the signal
+    # Reduces sensitivity to regime-specific volatility shocks
+    vol_adj_mom = EMA(ret, 20) / (TS_STD(ret, 20) + 1e-9)
     
-    # 3. Liquidity Adjustment (Amihud-like proxy): Reward liquidity, penalize cost
-    # Using inverse turnover/value proxy to dampen signals in illiquid names
-    liq_proxy = ZSCORE(RANK(TS_MEAN(val, 60)))
+    # 3. Combine microstructure and momentum components
+    # Using rank-based interaction to ensure cross-sectional robustness
+    # The factor combines relative price strength with intraday VWAP pressure
+    raw_signal = RANK(vol_adj_mom) + RANK(vwap_div)
     
-    # 4. Macro-conditioning: Momentum persistence is often FX-regime dependent
-    # Multiply momentum by the 60-day trend of USDRUB to capture regime alpha
-    fx_trend = SLOPE_T(usdrub, 60)
-    
-    # Combine components: Momentum * Conviction * Liquidity * Macro-regime
-    # We use ZSCORE and RANK to ensure cross-sectional normalcy and robustness
-    raw_signal = RANK(mom) * RANK(abnormal_vol) * (1.0 + 0.1 * fx_trend)
-    
-    # Apply DECAYLINEAR to smooth the factor trajectory over 20 bars
-    # This matches the informational persistence of MOEX momentum while reducing turnover
+    # 4. Smoothing for Turnover Control
+    # DECAYLINEAR (20-day) reduces churn and aligns with informational persistence
+    # This keeps turnover lower than the 29.4 signal_turnover_ann observed in the parent
     return DECAYLINEAR(raw_signal, 20)
```

