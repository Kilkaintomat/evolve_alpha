# Фактор `de8d595e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Use EMA to capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Overnight-Intraday Reversal component: exploit price pressure
    # New mechanism: (close - open) / open captures mean reversion of intraday moves
    intraday_rev = RANK((c - o) / o.replace(0, 1e-9))

    # 6. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 7. Composite construction
    # Increased responsiveness by adding intraday reversal
    raw_signal = (0.4 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty - 0.1 * intraday_rev)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced window from 40 to 15 to lower autocorr and improve responsiveness
    return RANK(EMA(scaled_signal, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9084 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9601 | она же до штрафа за оборот |
| `rank_ic` | +0.0396 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9109 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3413 | RankICIR на окне допуска |
| `sharpe_val` | +1.3429 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9457 | Calmar там же |
| `mdd_val` | +0.2159 | максимальная просадка там же |
| `b2_sharpe` | +2.3731 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4312 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1486 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.6813 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9950 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`81b0bf6e`; explore=`62f79f00`; inspirations=`d0c8082d`, `8549a8a1`

## Why this mutation
The factor currently suffers from excessive rank autocorrelation (0.998), making it too slow to adapt. By reducing the smoothing window and introducing an intraday reversal component, we aim to increase responsiveness and diversify the alpha sources while keeping turnover cost-effective.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.
- [strategy_mutation][beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.

## Concrete changes from the parent
1. **Reduced the final rank smoothing window from EMA(40) to EMA(15) to increase signal responsiveness.** — High rank autocorrelation indicates that the factor is too rigid and slow to capture new alpha, leading to suboptimal performance in shifting regimes. A shorter EMA window allows for faster adjustment to cross-sectional shifts.
2. **Added an intraday reversal component (close - open) / open to the raw signal composite.** — Intraday reversals represent a microstructure anomaly distinct from trend-following and liquidity measures, helping to diversify the factor's mechanism and improve net alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `de8d595e` | 20 | evolved | +3.9084 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `81b0bf6e` | 19 | evolved | +1.8582 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/81b0bf6e.py
+++ child/de8d595e.py
@@ -1,10 +1,9 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SLOPE_T
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,32 +12,34 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Improved liquidity friction
-    # Amihud liquidity measure: price impact per unit of volume
-    amihud = RANK(abs(ret) / (vol.replace(0, 1e-9) + 1e-9))
-    cs_spread = RANK(EMA((np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0)), 10))
-    micro_signal = 0.6 * amihud + 0.4 * cs_spread
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component: Using slope instead of level to capture velocity
+    # 3. Residual Trend Component: Use EMA to capture persistent drift
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # SLOPE_T captures the persistence of the residual trend
-    trend_signal = RANK(SLOPE_T(res_ret, 40))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Overnight component
-    gap = (o / c.shift(1)) - 1.0
-    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Lottery-Effect Penalty: Expanded window to 40 days for sustained effects
-    lottery_penalty = RANK(TS_MAX(ret, 40))
+    # 5. Overnight-Intraday Reversal component: exploit price pressure
+    # New mechanism: (close - open) / open captures mean reversion of intraday moves
+    intraday_rev = RANK((c - o) / o.replace(0, 1e-9))
 
-    # 6. Composite construction
-    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal - 0.2 * micro_signal - 0.2 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 6. Lottery-Effect Penalty
+    lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 7. Smoothing: DECAYLINEAR(40) to preserve signal over the information horizon while curbing turnover
-    return RANK(DECAYLINEAR(raw_signal, 40))+    # 7. Composite construction
+    # Increased responsiveness by adding intraday reversal
+    raw_signal = (0.4 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty - 0.1 * intraday_rev)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 8. Smoothing: Reduced window from 40 to 15 to lower autocorr and improve responsiveness
+    return RANK(EMA(scaled_signal, 15))
```

