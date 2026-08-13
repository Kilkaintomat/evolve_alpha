# Фактор `1f3fc7e7` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, TS_MAX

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
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5)) # Faster smoothing to capture intraday noise

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Overnight component: Sentiment divergence
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Lottery effect penalty: Avoid volatile junk by penalizing high recent max returns
    # This mitigates the poor tail-risk management reflected by the negative Martin ratio
    lottery_penalty = RANK(TS_MAX(ret, 5))

    # 6. Composite construction: combine signals with term-structure scaling
    # Include lottery penalty to filter out extreme volatile outliers
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Use DECAYLINEAR to improve responsiveness over static EMA
    # Reduces autocorrelation and improves information incorporation
    return RANK(DECAYLINEAR(raw_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5383 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6473 | она же до штрафа за оборот |
| `rank_ic` | +0.0365 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.9200 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0152 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3863 | RankICIR на окне допуска |
| `sharpe_val` | +1.4143 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8997 | Calmar там же |
| `mdd_val` | +0.2407 | максимальная просадка там же |
| `b2_sharpe` | +2.3340 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4421 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1239 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.6004 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9793 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9985 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61ee87e7`; explore=`c2f7eaca`; inspirations=`543b961d`, `5883c1be`

## Why this mutation
The current signal suffers from high stagnation (autocorr 0.991) and poor tail management. By shifting from linear EMA smoothing to a faster decay and incorporating a max-return penalty to filter lottery-style junk, I aim to improve responsiveness and the Martin recency ratio simultaneously.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation][beneficial][high]: Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.

## Concrete changes from the parent
1. **Increased signal responsiveness by replacing EMA smoothing with a shorter-window DECAYLINEAR filter.** — High raw autocorrelation (0.991) indicates the signal is too sluggish to capture regime shifts; shortening the smoothing window allows the model to react faster to market information.
2. **Incorporated a lottery-effect penalty by subtracting the rank of recent maximum daily returns.** — High-volatility lottery stocks often underperform; penalizing names with extreme recent daily gains improves tail-risk management and aligns with the observed need to improve the Martin recency ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f3fc7e7` | 18 | evolved | +3.5383 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61ee87e7.py
+++ child/1f3fc7e7.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -15,29 +15,30 @@
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
     hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(EMA(hl_ratio, 5)) # Faster smoothing to capture intraday noise
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Parkinson range as a cleaner intraday volatility measure
+    # 2. Dynamic Volatility Term Structure
     park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component with Volatility-Adjusted Stability
-    # Use residual returns normalized by a rolling regime-aware volatility measure
+    # 3. Residual Trend Component
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Trend quality: ratio of mean return to standard deviation
     trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
 
-    # 4. Overnight component: Sentiment divergence with liquidity context
+    # 4. Overnight component: Sentiment divergence
     gap = (o / c.shift(1)) - 1.0
     rel_vol = vol / TS_MEAN(vol, 60)
     gap_signal = RANK(gap) * RANK(rel_vol)
 
-    # 5. Composite construction: combine signals with term-structure scaling
-    # Volatility term structure acts as a regime-filter for momentum
-    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 5. Lottery effect penalty: Avoid volatile junk by penalizing high recent max returns
+    # This mitigates the poor tail-risk management reflected by the negative Martin ratio
+    lottery_penalty = RANK(TS_MAX(ret, 5))
 
-    # 6. Smoothing: Dynamic EMA window to improve responsiveness over static decay
-    # This mitigates the excessive stability (autocorr 0.994) of the previous version
-    return RANK(EMA(raw_signal, 15))+    # 6. Composite construction: combine signals with term-structure scaling
+    # Include lottery penalty to filter out extreme volatile outliers
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 7. Smoothing: Use DECAYLINEAR to improve responsiveness over static EMA
+    # Reduces autocorrelation and improves information incorporation
+    return RANK(DECAYLINEAR(raw_signal, 8))
```

