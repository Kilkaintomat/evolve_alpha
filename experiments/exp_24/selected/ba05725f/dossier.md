# Фактор `ba05725f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
    # Use 250-day rolling beta to isolate stock-specific price action
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Decompose returns into overnight and intraday components
    # Captured microstructure friction in the gap to lower style correlation
    overnight = (o / c.shift(1)) - 1
    
    # 3. Volume-Conditioned Flow: Normalize by dollar volume
    # Amihud-style impact proxy to capture microstructure noise/alpha
    # Adjusting by overnight gap to diversify signals beyond pure momentum
    flow_signal = (neutral_ret + overnight) / (v + 1e-9)
    
    # 4. Dynamic Volatility Scaling
    # Normalize by trailing 20-day standard deviation to manage drawdown risk
    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
    scaled_signal = flow_signal / vol_adj
    
    # 5. Smoothing: Decay-linear prioritizes recent information for recency-weighting
    # Increased window to 75 to balance responsiveness with turnover reduction
    smoothed = DECAYLINEAR(scaled_signal, 75)
    
    # Return cross-sectional rank for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2296 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3224 | она же до штрафа за оборот |
| `rank_ic` | +0.0203 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4268 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2568 | RankICIR на окне допуска |
| `sharpe_val` | +1.6518 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2681 | Calmar там же |
| `mdd_val` | +0.2567 | максимальная просадка там же |
| `b2_sharpe` | +2.6353 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0983 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.1169 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9743 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0599a098`; explore=`b9d18694`; inspirations=`7cf4b230`, `98a6f4be`

## Why this mutation
The current signal suffers from high turnover and style crowding. By introducing an overnight gap component and lengthening the decay window, we decompose the price action to lower style correlation and reduce trading friction, improving the fitness-adjusted RankICIR.

## Insights used
- The signal uses Amihud-style impact (ret/value) which is effective. However, the 45-day DECAYLINEAR smoothing results in high signal_turnover_ann (49.8), penalizing the fitness significantly.
- Style correlation (0.748) is high, indicating proximity to existing momentum/reversal factors. Incorporate an overnight-gap component ((open/close)-1) to decompose price action and lower style_max_corr.
- Current decay window (45) is too aggressive for the turnover penalty. Increasing the window to 60-90 will reduce turnover and potentially improve the Recency-weighted RankICIR by slowing churn.

## Concrete changes from the parent
1. **Integrated an overnight gap component ((open/close)-1) into the idiosyncratic return signal.** — Decomposing returns into overnight and intraday components reduces style correlation by shifting the signal away from simple pure-momentum drift, allowing for more idiosyncratic alpha discovery.
2. **Extended the DECAYLINEAR smoothing window from 45 to 75 bars.** — Increasing the decay window forces lower rank churn, which mitigates the turnover regularizer penalty at the cost of slight responsiveness, leading to a better net fitness score.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba05725f` | 6 | evolved | +2.2296 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0599a098.py
+++ child/ba05725f.py
@@ -1,33 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-import numpy as np
-from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, RANK
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract input data for calculation
-    c = panel['adj_close'].unstack('secid')
+    # Unstacking raw data fields
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # Calculate directional consistency: count up vs down days
-    # Using a 5-day window as a base for directional bias
-    up = (c > SHIFT(c, 1)).astype(float)
-    dn = (c < SHIFT(c, 1)).astype(float)
-    directional_count = TS_MEAN(up, 5) - TS_MEAN(dn, 5)
-
-    # Normalize by liquidity to weight conviction of directional moves
-    # Higher turnover increases the weight of directional consistency
-    liquidity_weighted = directional_count * turnover
-
-    # Neutralize beta exposure to ensure the signal captures idiosyncratic alpha
-    # Estimate beta on a 250-day window to remain robust
+    
+    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
+    # Use 250-day rolling beta to isolate stock-specific price action
     beta = REGBETA(ret, mkt_ret, 250)
-    neutral_signal = liquidity_weighted - (beta.shift(1) * mkt_ret)
-
-    # Apply decaylinear to smooth the signal and reduce turnover
-    # This stabilizes the rank series and improves the penalty-adjusted fitness
-    smoothed_signal = DECAYLINEAR(neutral_signal, 10)
-
-    # Final cross-sectional ranking
-    return RANK(smoothed_signal)+    neutral_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Decompose returns into overnight and intraday components
+    # Captured microstructure friction in the gap to lower style correlation
+    overnight = (o / c.shift(1)) - 1
+    
+    # 3. Volume-Conditioned Flow: Normalize by dollar volume
+    # Amihud-style impact proxy to capture microstructure noise/alpha
+    # Adjusting by overnight gap to diversify signals beyond pure momentum
+    flow_signal = (neutral_ret + overnight) / (v + 1e-9)
+    
+    # 4. Dynamic Volatility Scaling
+    # Normalize by trailing 20-day standard deviation to manage drawdown risk
+    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
+    scaled_signal = flow_signal / vol_adj
+    
+    # 5. Smoothing: Decay-linear prioritizes recent information for recency-weighting
+    # Increased window to 75 to balance responsiveness with turnover reduction
+    smoothed = DECAYLINEAR(scaled_signal, 75)
+    
+    # Return cross-sectional rank for long-only book construction
+    return RANK(smoothed)
```

