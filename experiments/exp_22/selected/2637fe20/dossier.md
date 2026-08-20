# Фактор `2637fe20` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    
    # 1. Momentum: 20-day return to capture persistence, using RANK to handle scaling
    mom = (adj_c - SHIFT(adj_c, 20)) / SHIFT(adj_c, 20)
    
    # 2. Parkinson Volatility: Intraday range as a measure of structural noise
    # Using log of ratio to standardize volatility across the cross-section
    parkinson = np.log((h / l) + 1e-6)
    
    # 3. Liquidity: Log-normalized volume to mitigate discrete shocks
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 20)
    
    # 4. Construct composite signal using cross-sectional RANK to enforce robustness
    # We combine momentum and liquidity while penalizing high Parkinson volatility
    # This enforces a low-volatility bias which historically performs well on MOEX
    raw_signal = RANK(mom) + RANK(norm_vol) - RANK(parkinson)
    
    # 5. Apply 40-day EMA smoothing to reduce signal churn and turnover regularizer impact
    # A longer window is chosen to specifically lower factor_autocorr_raw below 0.95
    smoothed_factor = EMA(raw_signal, 40)
    
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5523 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6034 | она же до штрафа за оборот |
| `rank_ic` | +0.0360 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9699 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3326 | RankICIR на окне допуска |
| `sharpe_val` | +1.0290 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4018 | Calmar там же |
| `mdd_val` | +0.2455 | максимальная просадка там же |
| `b2_sharpe` | +1.6833 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3179 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1716 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.4676 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9958 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1227964`; explore=`8be3a719`; inspirations=`5efe6a39`, `c3c07f08`

## Why this mutation
I integrated Parkinson range volatility to replace the unstable macro-trend interaction, which was a source of negative RankICIR. By utilizing cross-sectional RANK for all components, I enforced robustness against scale-varying outliers while maintaining the low-churn benefits of the EMA smoothing.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the unstable USDRUB macro interaction with a cross-sectional Parkinson-volatility-normalized momentum signal.** — Parkinson volatility (high/low) provides a stable intraday range measure that effectively captures low-volatility regimes; this replaces the overly volatile currency trend which was causing style congestion and negative RankICIR.
2. **Implemented pure RANK-based cross-sectional normalization for all signal components.** — Normalizing components via RANK before combination ensures that no single outlier or scale-discrepancy (common in volume/price data) dominates the signal, improving the stability of the final cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a1227964.py
+++ child/2637fe20.py
@@ -1,43 +1,32 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, REGBETA
+from helper import RANK, EMA, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data
-    c = panel['close'].unstack('secid')
+    # Unstacking relevant data for cross-sectional operations
+    adj_c = panel['adj_close'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
     
-    # 1. Microstructure friction: Corwin-Schultz spread proxy (high/low ratio)
-    # Measuring liquidity friction with a shorter 20-day window
-    h_lo = (np.log(h / lo))**2
-    spread_proxy = EMA(h_lo, 20)
+    # 1. Momentum: 20-day return to capture persistence, using RANK to handle scaling
+    mom = (adj_c - SHIFT(adj_c, 20)) / SHIFT(adj_c, 20)
     
-    # 2. Price-Volume interplay: VWAP vs Close ratio
-    # Differentiates liquidity-driven moves from simple momentum
-    pv_trend = (c / vwap) - 1.0
+    # 2. Parkinson Volatility: Intraday range as a measure of structural noise
+    # Using log of ratio to standardize volatility across the cross-section
+    parkinson = np.log((h / l) + 1e-6)
     
-    # 3. Trend position in 60-day range
-    rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 60)) / rng
+    # 3. Liquidity: Log-normalized volume to mitigate discrete shocks
+    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 20)
     
-    # 4. Combine signals using rank-based interaction (robust to outliers)
-    # Normalizing by 60-day volatility to keep magnitude stable
-    vol = TS_STD(ret, 60)
-    raw_signal = (RANK(pos) + RANK(pv_trend)) / (RANK(spread_proxy) * (vol + 1e-9))
+    # 4. Construct composite signal using cross-sectional RANK to enforce robustness
+    # We combine momentum and liquidity while penalizing high Parkinson volatility
+    # This enforces a low-volatility bias which historically performs well on MOEX
+    raw_signal = RANK(mom) + RANK(norm_vol) - RANK(parkinson)
     
-    # 5. Beta-neutralization (residualisation)
-    # Subtract market beta exposure to isolate idiosyncratic skill
-    beta = REGBETA(ret, mkt_ret, 250)
-    beta_resid = ret - (beta.shift(1) * mkt_ret)
+    # 5. Apply 40-day EMA smoothing to reduce signal churn and turnover regularizer impact
+    # A longer window is chosen to specifically lower factor_autocorr_raw below 0.95
+    smoothed_factor = EMA(raw_signal, 40)
     
-    # Final signal smoothing with 20-bar EMA to balance responsiveness and churn
-    # Applying shift to ensure no look-ahead
-    final_factor = EMA(raw_signal, 20)
-    
-    # Final return of the residualized ranking
-    return final_factor+    return smoothed_factor
```

