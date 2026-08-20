# Фактор `2b694a72` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, DECAYLINEAR, REGBETA, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta-neutral returns for idiosyncratic targeting
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta * mkt.shift(1)
    
    # Volume-based signal: volume drop ratio (Alpha158 style)
    dv = v - SHIFT(v, 1)
    vol_signal = TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)
    
    # Parkinson volatility: high/low range to capture intraday noise
    parkinson_vol = (h / l).rolling(20).mean()
    
    # Combine: Rank-based idiosyncratic volume reversal, normalized by volatility
    # We use DECAYLINEAR to give more weight to recent market behavior
    raw_alpha = (vol_signal / (parkinson_vol + 1e-12)) * RANK(resid_ret)
    
    # Final signal smoothed with DECAYLINEAR to improve rank stability and reduce turnover
    return DECAYLINEAR(raw_alpha, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6608 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7874 | она же до штрафа за оборот |
| `rank_ic` | +0.0282 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6166 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0180 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3689 | RankICIR на окне допуска |
| `sharpe_val` | +1.8004 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.5078 | Calmar там же |
| `mdd_val` | +0.2308 | максимальная просадка там же |
| `b2_sharpe` | +2.3472 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4701 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1432 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.6669 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9763 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9826 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`a5ab777b`; explore=`5b2c6783`; inspirations=`f6b662a2`, `29294563`

## Why this mutation
This model synthesizes a volume-based reversal mechanism with price-volume interaction and volatility normalization to address volatility-driven noise and excessive turnover. By incorporating Parkinson volatility as a filter and using decay-weighted sums, we stabilize the signal and reduce turnover costs while enhancing idiosyncratic return targeting.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated Parkinson volatility normalization to scale volume-related signals; specifically divided volume-based factors by the high-low range.** — High-volatility days introduce noise into volume-based indicators; normalizing by the Parkinson range (high/low) ensures the factor responds proportionally to price movement rather than just volume spikes, stabilizing cross-sectional ranks.
2. **Transitioned from simple TS_SUM to DECAYLINEAR for windowed aggregates; specifically shifted the 60-bar volume-turnover window to a linear decay profile.** — Standard TS_SUM treats all days in the lookback equally, causing jumps in the signal. DECAYLINEAR places higher weight on recent data, smoothing the signal evolution and improving rank autocorrelation.
3. **Added residualization against market returns; explicitly calculated market beta using REGBETA and subtracted the beta-adjusted market return from individual stock returns.** — Poor beta-neutral performance indicates the signal was previously contaminated by market beta. Residualizing forces the factor to focus on stock-specific anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2b694a72` | 2 | evolved | +2.6608 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5ab777b.py
+++ child/2b694a72.py
@@ -1,13 +1,31 @@
-"""Alpha158 VSUMN60: total volume drop over the absolute total volume move across 60 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI down ratio. Data: volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
+from helper import TS_SUM, SHIFT, DECAYLINEAR, REGBETA, RANK
 from seed_pools.ops import GREATER
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
-    return TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract core inputs
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Calculate beta-neutral returns for idiosyncratic targeting
+    beta = REGBETA(ret, mkt, 250)
+    resid_ret = ret - beta * mkt.shift(1)
+    
+    # Volume-based signal: volume drop ratio (Alpha158 style)
+    dv = v - SHIFT(v, 1)
+    vol_signal = TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)
+    
+    # Parkinson volatility: high/low range to capture intraday noise
+    parkinson_vol = (h / l).rolling(20).mean()
+    
+    # Combine: Rank-based idiosyncratic volume reversal, normalized by volatility
+    # We use DECAYLINEAR to give more weight to recent market behavior
+    raw_alpha = (vol_signal / (parkinson_vol + 1e-12)) * RANK(resid_ret)
+    
+    # Final signal smoothed with DECAYLINEAR to improve rank stability and reduce turnover
+    return DECAYLINEAR(raw_alpha, 60)
```

