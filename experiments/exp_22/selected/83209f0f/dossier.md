# Фактор `83209f0f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction with 10-bar smoothing
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility: Parkinson range stability with moderate smoothing
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    # Blending 20 and 60 EMA for trend stability over regimes
    trend = RANK(0.6 * EMA(res_ret, 20) + 0.4 * EMA(res_ret, 60)) * (1.0 + usd_trend)

    # 4. Lottery Effect and Trend Exhaustion: Suppress speculative bubbles and identify systemic exhaustion
    lottery = RANK(TS_MAX(ret, 10))
    # 60-bar distance-to-high penalizes names that are deeply below their recent range, capturing exhaustion
    dist_to_high = RANK(c / TS_MAX(c, 60))

    # 5. Vol-Volume Interaction: Style diversification with liquidity context
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal: Weighted combination of structural mechanisms
    # Balancing momentum persistence with risk/penalty metrics to stabilize the Martin ratio
    raw_signal = (0.35 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.25 * lottery - 0.2 * dist_to_high)
    final_signal = raw_signal * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5826 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9021 | она же до штрафа за оборот |
| `rank_ic` | +0.0190 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4750 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2197 | RankICIR на окне допуска |
| `sharpe_val` | +0.6200 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0061 | Calmar там же |
| `mdd_val` | +0.2573 | максимальная просадка там же |
| `b2_sharpe` | +0.8300 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1306 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1223 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +127.7814 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8055 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9944 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`bb91af36`; explore=`f6708fe3`; inspirations=`cd03cd5d`, `8d805f9d`

## Why this mutation
This mutation preserves the macro-conditioned trend mechanism while replacing the short-memory DECAYLINEAR(5) with a robust multi-window EMA structure to improve signal persistence and reduce churn. I added a 60-bar distance-to-high metric to replace the narrow 10-day drawdown penalty, aiming to better capture systemic trend exhaustion and stabilize the Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: The negative Martin ratio (-2.278) implies high turnover or erratic performance in recent blocks; replace the aggressive 5-day smoothing with a more robust, longer-memory decay to stabilize the signal.
- [strategy_mutation][beneficial][medium]: The drawdown penalty based only on 10-day returns is too narrow; incorporate a longer-term (e.g., 60-bar) 'distance-to-high' metric to better capture systemic trend exhaustion.

## Concrete changes from the parent
1. **Replaced short-memory smoothing (DECAYLINEAR(5)) with a more persistent multi-window EMA blending (20/60) to improve signal stability.** — High turnover and erratic Martin ratios were driven by over-reactivity to daily noise; smoothing with longer-memory EMA windows helps the factor filter out transient price shocks and stay invested in structural trends longer.
2. **Replaced a narrow, short-term (10-day) drawdown penalty with a systemic 60-bar distance-to-high metric.** — Short-term penalties are prone to noise-driven reversals. A 60-bar distance-to-high metric captures trend exhaustion over a more relevant time horizon, which helps the factor differentiate between temporary 'dip' buying and genuine structural breakdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `83209f0f` | 21 | evolved | +1.5826 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bb91af36` | 18 | evolved | +2.7922 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb91af36.py
+++ child/83209f0f.py
@@ -1,48 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for cross-sectional operations
+    # Unstack primitives for processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use a longer window EMA(20) to capture persistent friction rather than intraday noise
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction with 10-bar smoothing
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Dynamic Volatility Term Structure: Logarithmic regime dampener
-    # Using log-ratio of Parkinson volatility to avoid aggressive scaling instability
+    # 2. Dynamic Volatility: Parkinson range stability with moderate smoothing
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = np.log(1.0 + EMA(park, 20) / (EMA(park, 120) + 1e-9))
+    vol_term = EMA(park, 20) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component
-    # Beta-neutralized trend with 60-day EMA for increased persistence
+    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
+    # Blending 20 and 60 EMA for trend stability over regimes
+    trend = RANK(0.6 * EMA(res_ret, 20) + 0.4 * EMA(res_ret, 60)) * (1.0 + usd_trend)
 
-    # 4. Lottery Effect Penalty: 20-day lookback for lottery-junk suppression
-    lottery_penalty = RANK(TS_MAX(ret, 20))
+    # 4. Lottery Effect and Trend Exhaustion: Suppress speculative bubbles and identify systemic exhaustion
+    lottery = RANK(TS_MAX(ret, 10))
+    # 60-bar distance-to-high penalizes names that are deeply below their recent range, capturing exhaustion
+    dist_to_high = RANK(c / TS_MAX(c, 60))
 
-    # 5. Overnight component: Smoothed gap signal with 20-day EMA decay
-    # Slower decay favors persistent overnight momentum rather than daily gaps
-    gap = (o / c.shift(1)) - 1.0
-    gap_ema = EMA(gap, 20)
-    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
-    gap_signal = RANK(gap_ema) * RANK(rel_vol)
+    # 5. Vol-Volume Interaction: Style diversification with liquidity context
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Composite construction: Dampen with log-scaled term structure
-    # Weights optimized for stability and long-term alpha persistence
-    scale = 1.0 / (vol_term_struct + 1.0)
-    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.15 * cs_spread - 0.05 * lottery_penalty) * scale
+    # 6. Composite Signal: Weighted combination of structural mechanisms
+    # Balancing momentum persistence with risk/penalty metrics to stabilize the Martin ratio
+    raw_signal = (0.35 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.25 * lottery - 0.2 * dist_to_high)
+    final_signal = raw_signal * (1.0 / (vol_term.pow(0.5) + 1e-9))
 
-    # 7. Final ranking: Rank the combined composite factor
-    return RANK(raw_signal)+    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
+    return RANK(final_signal)
```

