# Фактор `70c33364` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adjusted prices for momentum and volume for liquidity filtering
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Macro-Regime Trigger: 120-day USDRUB trend as a smooth multiplier
    # Using tanh creates a continuous transition rather than a binary flip to reduce signal churn
    usd_trend = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
    macro_regime = np.tanh(usd_trend * 10)

    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using 120-day EMA to smooth out high-frequency noise and capture persistent costs
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 3. Beta-neutralized trend component with 120-day window
    # Longer window reduces churn and captures persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Liquidity-weighted gap component with increased smoothing
    # Using 120-day EMA to minimize turnover
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 5. Composite construction: combine signals with smooth macro adaptation
    # Penalize high cs_spread as a liquidity-risk cost
    raw_signal = (0.5 * trend_signal * macro_regime + 0.3 * gap_signal - 0.2 * cs_spread)

    # 6. Final ranking for cross-sectional stability
    # RANK ensures signal range is bounded across the cross-section
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8328 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0513 | она же до штрафа за оборот |
| `rank_ic` | +0.0205 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0139 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2251 | RankICIR на окне допуска |
| `sharpe_val` | +1.0570 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3737 | Calmar там же |
| `mdd_val` | +0.2752 | максимальная просадка там же |
| `b2_sharpe` | +1.3903 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2419 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0927 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +87.4227 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9116 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9935 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b37f8fc3`; explore=`04eb3115`; inspirations=`25844ca2`, `c021bc42`

## Why this mutation
Acting on insights regarding signal turnover (signal_turnover_ann) and noisy macro coupling (hard sign() of USDRUB), I have replaced the binary regime flip with a smooth tanh-based multiplier and introduced a Corwin-Schultz liquidity component to improve microstructure alpha. The strategy blends the proven trend-following mechanism with a more robust, liquidity-sensitive framework to lower turnover while increasing the information content (RankIC).

## Insights used
- [strategy_mutation][harmful][high]: The macro_regime multiplier uses a hard sign() function on USDRUB trends, causing binary, unstable signal flips. Replace with a smooth sigmoid or tanh transform to dampen regime-switching noise.
- [turnover_reduction][beneficial][high]: The signal_turnover_ann (79.4) is inefficient given the RankIC (0.0126). Increase EMA smoothing windows (e.g., from 60 to 120+) on gap_signal and raw_signal to improve factor_autocorr_raw.
- [mechanism_expansion][beneficial][medium]: The current gap_signal uses open/close price. Introduce microstructure-based liquidity signals like the Corwin-Schultz spread (high/low price ratios) to better capture intraday volatility and liquidity risk premiums.

## Concrete changes from the parent
1. **Replaced the binary hard-sign macro multiplier with a smooth tanh-based regime adaptation.** — Binary signal flips create excessive turnover and regime-dependent instability. Using hyperbolic tangent creates a smooth transition across macro states, dampening regime-switch noise.
2. **Integrated Corwin-Schultz spread as a liquidity-risk penalty component.** — Adding a microstructure cost factor captures information about adverse selection or liquidity friction, which is often mispriced in raw momentum, helping to decohere the signal from pure style momentum.
3. **Doubled EMA smoothing window lengths for all core components (60 -> 120 days).** — Reducing signal frequency is necessary to improve the RankIC-to-turnover ratio. Longer windows filter transient noise, increasing the fidelity of the persistent alpha components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b37f8fc3.py
+++ child/70c33364.py
@@ -1,42 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unstacking core data for cross-sectional processing
+    # Using adjusted prices for momentum and volume for liquidity filtering
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # 1. Macro-Regime Trigger: 120-day USDRUB trend as a smooth multiplier
+    # Using tanh creates a continuous transition rather than a binary flip to reduce signal churn
+    usd_trend = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
+    macro_regime = np.tanh(usd_trend * 10)
+
+    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Using 120-day EMA to smooth out high-frequency noise and capture persistent costs
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(EMA(hl_ratio, 120))
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
-
-    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
+    # 3. Beta-neutralized trend component with 120-day window
+    # Longer window reduces churn and captures persistent drift
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 4. Lottery Effect: Penalty for speculative bubbles
-    lottery = RANK(TS_MAX(ret, 5))
+    # 4. Liquidity-weighted gap component with increased smoothing
+    # Using 120-day EMA to minimize turnover
+    gap = (o / c_prev) - 1.0
+    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))
 
-    # 5. Vol-Volume Interaction: Style diversification
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Composite construction: combine signals with smooth macro adaptation
+    # Penalize high cs_spread as a liquidity-risk cost
+    raw_signal = (0.5 * trend_signal * macro_regime + 0.3 * gap_signal - 0.2 * cs_spread)
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
-
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
-
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
-    return RANK(DECAYLINEAR(normed, 5))+    # 6. Final ranking for cross-sectional stability
+    # RANK ensures signal range is bounded across the cross-section
+    return RANK(raw_signal)
```

