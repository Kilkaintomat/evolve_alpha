# Фактор `407b1085` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Overnight component
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Lottery-Effect Penalty: Rank of 5-day max return to avoid volatile junk
    lottery_penalty = RANK(TS_MAX(ret, 5))

    # 6. Composite construction: combine signals with term-structure scaling
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Faster DECAYLINEAR(7) to reduce autocorrelation and increase responsiveness
    return RANK(DECAYLINEAR(raw_signal, 7))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6683 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7701 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4484 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3658 | RankICIR на окне допуска |
| `sharpe_val` | +1.3259 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6780 | Calmar там же |
| `mdd_val` | +0.2616 | максимальная просадка там же |
| `b2_sharpe` | +2.5586 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4856 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1329 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.7145 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9805 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9987 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5883c1be`; explore=`61ee87e7`; inspirations=`c2f7eaca`, `55e4bfdf`

## Why this mutation
I am improving the signal responsiveness by replacing the static 15-day EMA with a faster 7-day decay to reduce autocorrelation, and incorporating a lottery-effect penalty (max daily return) to manage tail risk. These changes address observed weaknesses in signal turnover and tail-risk management while retaining the robust multi-factor construction.

## Insights used
- [strategy_mutation] (harmful) (high): Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation] (beneficial) (high): Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.

## Concrete changes from the parent
1. **Replaced EMA(15) smoothing with a DECAYLINEAR(7) kernel.** — This increases signal turnover and responsiveness to immediate market regime shifts, addressing the high autocorrelation (0.991) identified as a bottleneck for fitness.
2. **Incorporated a negative lottery-effect penalty using the rank of 5-day rolling maximum daily returns.** — High-volatility lottery stocks often exhibit negative forward returns; penalizing these improves the tail-risk management reflected by the low Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `407b1085` | 16 | evolved | +3.6683 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5883c1be` | 3 | evolved | +0.5934 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5883c1be.py
+++ child/407b1085.py
@@ -1,35 +1,41 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, TS_MEAN, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    
-    # Overnight gap component (normalized) to catch opening price inefficiencies
+    l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 10))
+
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+
+    # 3. Residual Trend Component
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+
+    # 4. Overnight component
     gap = (o / c.shift(1)) - 1.0
-    
-    # Abnormal volume: 10-day window captures shorter-term institutional shocks
-    vol_ma = TS_MEAN(v, 10)
-    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
-    
-    # Normalized price channel: 5-day window to emphasize short-term price momentum/reversal
-    rng = (TS_MAX(h, 5) - TS_MIN(lo, 5)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 5)) / rng
-    
-    # Signal: Rank the correlation, then ZSCORE for uniform cross-sectional cross-comparison
-    # Using 5-day TS_CORR to be more reactive to MOEX liquidity
-    raw_signal = TS_CORR(RANK(pos), RANK(abnormal_vol), 5)
-    
-    # Combine price-position with gap reversal, applying a volatility-adaptive weight
-    # Short-term vol approximation using High/Low range
-    vol_dampener = 1.0 / (TS_MEAN(h / lo, 5))
-    combined = -1.0 * (0.6 * ZSCORE(raw_signal) + 0.4 * ZSCORE(gap) * vol_dampener)
-    
-    # DECAYLINEAR(5) smooths the result, balancing reactive alpha with turnover constraints
-    return DECAYLINEAR(combined, 5)+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap) * RANK(rel_vol)
+
+    # 5. Lottery-Effect Penalty: Rank of 5-day max return to avoid volatile junk
+    lottery_penalty = RANK(TS_MAX(ret, 5))
+
+    # 6. Composite construction: combine signals with term-structure scaling
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 7. Smoothing: Faster DECAYLINEAR(7) to reduce autocorrelation and increase responsiveness
+    return RANK(DECAYLINEAR(raw_signal, 7))
```

