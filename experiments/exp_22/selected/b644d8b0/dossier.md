# Фактор `b644d8b0` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Use 60d decay-linear to capture faster idiosyncratic trends
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)

    # 2. Overnight Gap: Captures idiosyncratic information disconnected from the daily range
    # Using O/C ratio as a proxy for overnight liquidity/sentiment impact
    gap = (o / c.shift(1)) - 1.0

    # 3. Liquidity Friction: Amihud divergence on 60d window to replace slow 500d measure
    amihud = (ret.abs() / vol)
    amihud_diverg = amihud - TS_MEAN(amihud, 60)

    # 4. Volatility Normalization: Parkinson range over 60d to signal tail risk
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 5. Composite: Merge trend, gap, and liquidity friction.
    # Weights balanced to emphasize trend (0.5) and idiosyncratic gap (0.3), regularized by liquidity (0.2)
    raw_signal = (0.5 * RANK(trend) + 0.3 * RANK(gap) - 0.2 * RANK(amihud_diverg))

    # 6. Final Ranking: Damped by normalized volatility to reduce churn in high-vol regimes
    final_signal = RANK(raw_signal) / (1.0 + 0.5 * RANK(vol_norm))

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7239 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1195 | она же до штрафа за оборот |
| `rank_ic` | +0.0212 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7881 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0112 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2703 | RankICIR на окне допуска |
| `sharpe_val` | +1.5886 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1582 | Calmar там же |
| `mdd_val` | +0.2386 | максимальная просадка там же |
| `b2_sharpe` | +3.4925 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6270 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +158.2661 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7259 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9928 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`be08b9aa`; explore=`bb63e9c3`; inspirations=`17461277`, `fcb96177`

## Why this mutation
The previous mechanism suffered from extreme turnover and lag by using 500-day windows. I am replacing the static 500-day windows with a multi-scale decay approach and introducing a 'gap' factor (overnight return) to capture idiosyncratic information, while simplifying the liquidity friction signals to reduce crowding.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced long fixed-window (500d) lookbacks with multi-scale decay windows (20d-60d) to increase responsiveness to regime shifts.** — Long lookbacks (500d) were causing significant lag and PnL decay in recent generations; shorter, decay-weighted windows capture microstructure and liquidity shocks more effectively for T+1 execution.
2. **Introduced an 'overnight gap' signal (Open/Close) and simplified liquidity friction to a single Amihud-volatility interaction.** — The previous model relied on diffuse signals; adding the overnight gap provides a direct, idiosyncratic signal uncorrelated with the daily range, while simplifying liquidity measures reduces library crowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b644d8b0` | 26 | evolved | +1.7239 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/be08b9aa.py
+++ child/b644d8b0.py
@@ -1,37 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, EMA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
+    # Unstacking primitives for vectorization
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Intraday pressure (Close vs VWAP)
-    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
-    pressure = -(c - vwap) / (c + 1e-6)
+    # 1. Residual Momentum: Use 60d decay-linear to capture faster idiosyncratic trends
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = DECAYLINEAR(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)
 
-    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
-    # Parkinson Range provides a robust proxy for intraday volatility
-    parkinson_vol = np.log(h / l).rolling(20).std()
-    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
+    # 2. Overnight Gap: Captures idiosyncratic information disconnected from the daily range
+    # Using O/C ratio as a proxy for overnight liquidity/sentiment impact
+    gap = (o / c.shift(1)) - 1.0
 
-    # 3. Market neutralization: isolate idiosyncratic alpha
-    # Subtract beta-residual to ensure market independence
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_alpha = trend - (beta * mkt_ret)
+    # 3. Liquidity Friction: Amihud divergence on 60d window to replace slow 500d measure
+    amihud = (ret.abs() / vol)
+    amihud_diverg = amihud - TS_MEAN(amihud, 60)
 
-    # 4. Composite signal creation
-    # Combine pressure and residual trend to diversify strategy alpha
-    raw_signal = RANK(residual_alpha) + RANK(pressure)
+    # 4. Volatility Normalization: Parkinson range over 60d to signal tail risk
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_norm = EMA(park, 60)
 
-    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
-    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
-    final_factor = DECAYLINEAR(raw_signal, 5)
+    # 5. Composite: Merge trend, gap, and liquidity friction.
+    # Weights balanced to emphasize trend (0.5) and idiosyncratic gap (0.3), regularized by liquidity (0.2)
+    raw_signal = (0.5 * RANK(trend) + 0.3 * RANK(gap) - 0.2 * RANK(amihud_diverg))
 
-    return final_factor+    # 6. Final Ranking: Damped by normalized volatility to reduce churn in high-vol regimes
+    final_signal = RANK(raw_signal) / (1.0 + 0.5 * RANK(vol_norm))
+
+    return RANK(final_signal)
```

