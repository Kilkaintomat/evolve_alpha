# Фактор `929bf305` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Amihud Liquidity Measure: |Ret| / Value for liquidity penalty
    amihud = abs(ret) / (val + 1e-6)

    # 4. Path Quality: Volatility-normalized distance to 20-day low
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)

    # 5. Macro Regime: Market trend filter based on 60-day EMA direction
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_filter = 10.0 * mkt_ema_fast

    # 6. Raw Alpha Construction: Include Amihud as diversity mechanism
    # Combine friction, flow, and mean-reversion with regime filtering
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (-0.3 * RANK(amihud)) + (1.0 * RANK(dist_to_low))
    raw_signal = raw_signal * regime_filter

    # 7. Smoothing: 30-day DECAYLINEAR to improve stability and reduce turnover costs
    # Increased window from 12 to 30 to lower signal churn
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # Return cross-sectional rank for execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3646 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4256 | она же до штрафа за оборот |
| `rank_ic` | +0.0109 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7195 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1439 | RankICIR на окне допуска |
| `sharpe_val` | +0.4999 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5544 | Calmar там же |
| `mdd_val` | +0.4599 | максимальная просадка там же |
| `b2_sharpe` | +0.7588 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1063 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1103 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.4126 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9914 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9801 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`6c99b1f0`; explore=`328562ea`; inspirations=`ba1371c6`, `d0193f1c`

## Why this mutation
The current factor shows high signal turnover and sensitivity to intraday noise. By replacing the short-window 12-day smoothing with a 30-day DECAYLINEAR and introducing an Amihud liquidity penalty, we lower turnover regularizer costs while improving signal persistence.

## Insights used
- High factor_autocorr_raw (0.965) and signal_turnover_ann (42.6) suggest the 12-day DECAYLINEAR smoothing is insufficient for reducing turnover costs. Increase smoothing window to 20-40 days to lower turnover regularizer.
- The Corwin-Schultz spread proxy is calculated on daily high/low. Incorporate the Amihud measure (abs(ret)/value) as an additional liquidity factor to increase the diversity of the mechanism beyond simple spread proxies.

## Concrete changes from the parent
1. **Increased the smoothing window from 12 to 30 days using DECAYLINEAR.** — Extending the smoothing window reduces sensitivity to high-frequency noise and lowers the annual turnover regularizer, which directly improves the fitness metric.
2. **Integrated an Amihud liquidity component (abs(ret)/value) into the raw signal construction.** — Adding a liquidity-based penalty component enhances the factor's mechanism by explicitly rewarding or penalizing assets based on transaction friction, increasing style diversity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `929bf305` | 15 | evolved | +1.3646 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c99b1f0` | 4 | evolved | +2.3149 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c99b1f0.py
+++ child/929bf305.py
@@ -1,44 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs for microstructure and liquidity analysis
-    c = panel['adj_close'].unstack('secid')
-    prev_c = SHIFT(c, 1)
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstack data for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # Component 1: Execution pressure (price relative to VWAP)
-    exec_pressure = (c - vwap) / (c + 1e-9)
-    
-    # Component 2: Overnight gap behavior (capturing news-driven bias)
-    gap_return = (o - prev_c) / (prev_c + 1e-9)
-    
-    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
-    # Higher turnover relative to value implies lower execution friction.
-    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
-    
-    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap_return)
-    z_impact = ZSCORE(impact_bias)
-    
-    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
-    raw_signal = z_exec + z_gap - z_impact
-    
-    # Measure Parkinson range volatility for adaptive signal scaling
-    # This captures intraday risk without the lag of close-to-close returns
-    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
-    
-    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
-    # This stabilizes the signal and reduces turnover in volatile market phases
-    adaptive_signal = raw_signal / (range_vol + 1e-9)
-    
-    # Return final cross-sectional rank for long-only book eligibility
-    return RANK(adaptive_signal)+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
+    hl_ratio = np.log(high / (low + 1e-9)) ** 2
+    cs_spread = hl_ratio.rolling(60).mean()
+
+    # 2. Abnormal Turnover: Institutional liquidity shock detection
+    turnover_mean = TS_MEAN(turnover, 20)
+    abnormal_turnover = turnover / (turnover_mean + 1e-9)
+
+    # 3. Amihud Liquidity Measure: |Ret| / Value for liquidity penalty
+    amihud = abs(ret) / (val + 1e-6)
+
+    # 4. Path Quality: Volatility-normalized distance to 20-day low
+    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
+    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)
+
+    # 5. Macro Regime: Market trend filter based on 60-day EMA direction
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    regime_filter = 10.0 * mkt_ema_fast
+
+    # 6. Raw Alpha Construction: Include Amihud as diversity mechanism
+    # Combine friction, flow, and mean-reversion with regime filtering
+    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (-0.3 * RANK(amihud)) + (1.0 * RANK(dist_to_low))
+    raw_signal = raw_signal * regime_filter
+
+    # 7. Smoothing: 30-day DECAYLINEAR to improve stability and reduce turnover costs
+    # Increased window from 12 to 30 to lower signal churn
+    smoothed_signal = DECAYLINEAR(raw_signal, 30)
+
+    # Return cross-sectional rank for execution
+    return RANK(smoothed_signal)
```

