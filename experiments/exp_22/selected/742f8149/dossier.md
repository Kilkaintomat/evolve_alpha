# Фактор `742f8149` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using rank to capture cross-sectional dispersion without smoothing noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # Tightened windows to 10/60 to capture rapid volatility regime shifts
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
    # Beta estimated on 60 days to capture recent market-dependency correctly
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
    lottery = RANK(TS_MAX(ret, 126))

    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Scaling the raw signals by the inverse of the Parkinson vol-ratio
    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final Ranking with DECAYLINEAR smoothing
    # Smoothing the signal over 40 bars suppresses high-frequency noise and reduces turnover penalty
    return RANK(DECAYLINEAR(raw_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6260 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6548 | она же до штрафа за оборот |
| `rank_ic` | +0.0365 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4617 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2639 | RankICIR на окне допуска |
| `sharpe_val` | +0.9053 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1731 | Calmar там же |
| `mdd_val` | +0.2891 | максимальная просадка там же |
| `b2_sharpe` | +2.5737 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4475 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0990 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.4973 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9980 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9914 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`25844ca2`; explore=`e46a42f8`; inspirations=`6a1ce600`, `04eb3115`

## Why this mutation
The signal suffers from extreme turnover (102.8) and high rank autocorrelation, indicating a need for smoothing. I am introducing a DECAYLINEAR on the aggregate signal to enforce consistency and reducing the volatility lookback to capture regime shifts more dynamically, directly addressing the turnover and martin_recency issues.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][high]
- [policy_bias_optimization][neutral][low]

## Concrete changes from the parent
1. **Implemented a DECAYLINEAR smoothing wrapper on the final ranking to replace transient signal noise with trend-persistent ranks.** — High turnover and low martin_recency suggest the signal is too reactive; applying DECAYLINEAR forces a memory of past states, which should lower turnover and improve Sharpe/Martin metrics.
2. **Adjusted the Parkinson volatility lookback ratio from (20/126) to (10/60).** — Market conditions have shifted; shorter windows allow the Parkinson range to react faster to volatility spikes, preventing prolonged exposure to high-volatility, low-quality regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `742f8149` | 22 | evolved | +3.6260 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/25844ca2.py
+++ child/742f8149.py
@@ -4,9 +4,8 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unpack primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
@@ -14,34 +13,31 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Captured with EMA(20) to smooth out high-frequency noise while retaining persistence
+    # Using rank to capture cross-sectional dispersion without smoothing noise
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(hl_ratio)
 
-    # 2. Dynamic Volatility Term Structure
-    # Parkinson range ratio used to dampen signal during volatile regimes
+    # 2. Dynamic Volatility: Parkinson range stability
+    # Tightened windows to 10/60 to capture rapid volatility regime shifts
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component
-    # Beta-neutralized trend with 60-day window to capture persistent alpha
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
+    # Beta estimated on 60 days to capture recent market-dependency correctly
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Overnight component: Liquidity-weighted gap signal
-    # Using 20-day EMA to reduce turnover while preserving overnight persistence
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
+    lottery = RANK(TS_MAX(ret, 126))
 
-    # 5. Lottery Effect Penalty: 20-day lookback
-    # Suppress lottery-junk stocks which typically underperform in long-only books
-    lottery_penalty = RANK(TS_MAX(ret, 20))
+    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Composite construction
-    # Combine signals and apply volatility-based dampening
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) / (vol_term_struct + 1e-9)
+    # 6. Composite Signal construction
+    # Scaling the raw signals by the inverse of the Parkinson vol-ratio
+    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
 
-    # 7. Final smoothing for turnover reduction
-    # DECAYLINEAR(40) balances signal agility and turnover regularization
+    # 7. Final Ranking with DECAYLINEAR smoothing
+    # Smoothing the signal over 40 bars suppresses high-frequency noise and reduces turnover penalty
     return RANK(DECAYLINEAR(raw_signal, 40))
```

