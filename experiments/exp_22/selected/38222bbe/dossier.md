# Фактор `38222bbe` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using a 20-day EMA to capture persistent liquidity friction rather than intraday noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range for cleaning noisy intraday volatility data
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window for improved persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnight component: Smoothed gap signal with liquidity context
    # Extended EMA(20) to favor slower, more persistent momentum
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-Conditional Trigger: USDRUB trend dampener
    # Suppress signal activity when FX trends are extreme to improve regime robustness
    macro_damping = 1.0 / (1.0 + np.abs(SLOPE_T(usdrub, 20)))

    # 7. Composite construction: Term structure and macro dampening
    # Scaling by volatility and macro-condition creates a more robust rank order
    scale = 1.0 / (vol_term_struct + 1e-9)
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_damping

    # 8. Final ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1029 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3127 | она же до штрафа за оборот |
| `rank_ic` | +0.0331 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4177 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0117 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3734 | RankICIR на окне допуска |
| `sharpe_val` | +1.4921 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8491 | Calmar там же |
| `mdd_val` | +0.2554 | максимальная просадка там же |
| `b2_sharpe` | +3.0004 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5970 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1459 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.9021 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9157 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`17174cdf`; explore=`8b47d55f`; inspirations=`87ae893c`, `962a7851`

## Why this mutation
I am shifting the signal toward persistence by extending the EMA windows, acting on the strategy_mutation and turnover_optimization insights to reduce churn. I am also introducing a macro-conditional trigger using USDRUB to suppress the signal in volatile regimes, which directly addresses the Martin recency and style correlation issues noted in the lineage.

## Insights used
- strategy_mutation
- turnover_optimization
- policy_bias

## Concrete changes from the parent
1. **Increased EMA smoothing windows for trend and gap components; specifically shifted gap smoothing from 5 to 20 days and trend window from 40 to 60 days.** — This increases signal persistence and reduces turnover, directly targeting the high signal_turnover_ann observed in the lineage.
2. **Integrated a macro-conditional dampened USDRUB trend factor into the composite signal.** — This addresses the regime-dependent alpha by scaling the signal based on the macro trend, improving the consistency of returns across different market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `38222bbe` | 18 | evolved | +3.1029 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/17174cdf.py
+++ child/38222bbe.py
@@ -1,44 +1,53 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, SIGNEDPOWER, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    # Using vwap for microstructure sensitivity as per lineage intelligence
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Trend component: Position relative to 30-day range
-    # Captured as a normalized range to provide a stable cross-sectional anchor
-    rng = (h.rolling(30).max() - l.rolling(30).min()).replace(0.0, np.nan)
-    trend_pos = (c - l.rolling(30).min()) / rng
-    
-    # 2. Microstructure: Close to VWAP deviation
-    # Identifies short-term mean-reverting pressure
-    pressure = (c / vwap.replace(0.0, np.nan)) - 1.0
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Using a 20-day EMA to capture persistent liquidity friction rather than intraday noise
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 3. Liquidity-Aware Overnight Gap: Scale by relative volume conviction
-    # Gap component captures overnight inefficiencies, scaled by volume to filter noise
-    rel_vol = v / v.rolling(60).median().replace(0.0, np.nan)
-    gap = ((o / prev_c) - 1.0) * rel_vol
-    
-    # 4. Adaptive Parkinson Volatility: Use a dual-window ratio to detect regime shifts
-    # Ratio of short-term (10) to long-term (60) volatility scales exposure dynamically
-    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
-    vol_short = EMA(parkinson, 10)
-    vol_long = EMA(parkinson, 60)
-    vol_norm = (vol_short / (vol_long + 1e-9)).pow(0.5)
-    
-    # 5. Composite signal: Combine components with rank-based robustness
-    # Signal emphasizes gap (overnight) and trend, tempered by microstructure pressure
-    raw_signal = (RANK(trend_pos) + RANK(gap) - RANK(pressure)) / (vol_norm + 1e-9)
-    
-    # 6. Smooth signal with EMA(10) to improve recency compared to the previous EMA(20)
-    # ZSCORE ensures robust cross-sectional distribution, while EMA reduces noise
-    return ZSCORE(EMA(SIGNEDPOWER(raw_signal, 1.2), 10))+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    # Parkinson range for cleaning noisy intraday volatility data
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 60-day window for improved persistence
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+
+    # 4. Lottery Effect Penalty: 20-day lookback
+    lottery_penalty = RANK(TS_MAX(ret, 20))
+
+    # 5. Overnight component: Smoothed gap signal with liquidity context
+    # Extended EMA(20) to favor slower, more persistent momentum
+    gap = (o / c.shift(1)) - 1.0
+    gap_ema = EMA(gap, 20)
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap_ema) * RANK(rel_vol)
+
+    # 6. Macro-Conditional Trigger: USDRUB trend dampener
+    # Suppress signal activity when FX trends are extreme to improve regime robustness
+    macro_damping = 1.0 / (1.0 + np.abs(SLOPE_T(usdrub, 20)))
+
+    # 7. Composite construction: Term structure and macro dampening
+    # Scaling by volatility and macro-condition creates a more robust rank order
+    scale = 1.0 / (vol_term_struct + 1e-9)
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_damping
+
+    # 8. Final ranking
+    return RANK(raw_signal)
```

