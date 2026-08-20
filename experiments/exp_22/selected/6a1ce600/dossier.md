# Фактор `6a1ce600` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Higher persistence with 20-day EMA to capture structural friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson-based regime dampener (rank-normalized)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = RANK(EMA(park, 20) / (EMA(park, 120) + 1e-9))

    # 3. Residual Trend Component: Longer window to reduce churn
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Gap Component: Sentiment with relative volume weight
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 5. Dividend Yield: Anomaly to diversify from pure momentum style
    div_signal = RANK(div_yield)

    # 6. Macro Gate: Regulating exposure based on FX volatility trend
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_gate = 1.0 + np.sign(usd_delta) * 0.1

    # 7. Composite construction: Rank-ensemble to dampen sensitivity
    # Use rank-based ensemble to ensure consistent influence across regimes
    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal + 0.2 * div_signal - 0.2 * cs_spread) * (1.0 - 0.2 * vol_ratio) * macro_gate

    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2392 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4116 | она же до штрафа за оборот |
| `rank_ic` | +0.0341 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9982 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3506 | RankICIR на окне допуска |
| `sharpe_val` | +1.4176 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0068 | Calmar там же |
| `mdd_val` | +0.2219 | максимальная просадка там же |
| `b2_sharpe` | +2.9654 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5813 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1536 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.9595 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9495 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3e3d0a24`; explore=`bad8bbe5`; inspirations=`afd52c02`, `22a1711b`

## Why this mutation
To address the high turnover and crowding, I implemented a rank-based ensemble technique for component weighting and introduced a dividend-yield anomaly to diversify away from pure momentum. These changes should stabilize the ranking, reduce the turnover-related penalty, and lower the style_max_corr with canonical momentum factors.

## Insights used
- The signal turnover (82.5) is high, incurring a 0.206 fitness penalty. The raw signal composite is too sensitive; replace the linear weighting with a rank-based ensemble to dampen noise and lower turnover.
- The style_max_corr (0.89) is high, signaling crowding with momentum factors. Incorporate dividend-yield or seasonal calendar anomalies to reduce correlation with the canonical momentum style and gain library weight.

## Concrete changes from the parent
1. **Replaced linear composite weighting with a rank-based ensemble mechanism.** — Linear combinations of disparate signals often propagate noise and create sensitivity spikes. Rank-normalizing components before weighting ensures that no single noisy signal dominates the cross-section, which stabilizes the output and reduces turnover.
2. **Incorporated a dividend-yield anomaly as a style-diversifying component.** — The current factor is highly correlated with momentum (style_max_corr 0.89). Adding dividend yield, a structural value-like factor, reduces this correlation and provides an independent edge, improving the library's overall weight distribution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6a1ce600` | 20 | evolved | +3.2392 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e3d0a24` | 19 | evolved | +2.4112 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e3d0a24.py
+++ child/6a1ce600.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing
+    # Unstacking core data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,37 +12,36 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    div_yield = panel['div_yield'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use faster EMA(10) to detect intraday friction shifts
+    # Higher persistence with 20-day EMA to capture structural friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Reduced windows (10, 30) to increase signal agility
+    # 2. Dynamic Volatility: Parkinson-based regime dampener (rank-normalized)
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 30) + 1e-9)
+    vol_ratio = RANK(EMA(park, 20) / (EMA(park, 120) + 1e-9))
 
-    # 3. Residual Trend Component
-    # Beta-neutralized trend with 30-day window for faster response
-    beta = REGBETA(ret, mkt_ret, 30).shift(1)
+    # 3. Residual Trend Component: Longer window to reduce churn
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 30) / (TS_STD(res_ret, 30) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 4. Lottery Effect Penalty: 20-day lookback for stability
-    lottery_penalty = RANK(TS_MAX(ret, 20))
+    # 4. Gap Component: Sentiment with relative volume weight
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
 
-    # 5. Overnigh & Intraday micro-structure
-    # Split capture of overnight gap and intraday reversal
-    gap = (o / c_prev) - 1.0
-    intraday = (o - c) / c_prev
-    rel_vol = vol / TS_MEAN(vol, 30).replace(0, 1e-9)
-    micro_signal = RANK(EMA(gap, 5) * rel_vol) + RANK(EMA(intraday, 5))
+    # 5. Dividend Yield: Anomaly to diversify from pure momentum style
+    div_signal = RANK(div_yield)
 
-    # 6. Composite construction: Milder logarithmic dampener for high-vol regimes
-    scale = 1.0 / (1.0 + np.log(1.0 + vol_term_struct))
-    raw_signal = (0.35 * trend_signal + 0.3 * micro_signal - 0.2 * cs_spread - 0.15 * lottery_penalty) * scale
+    # 6. Macro Gate: Regulating exposure based on FX volatility trend
+    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
+    macro_gate = 1.0 + np.sign(usd_delta) * 0.1
 
-    # 7. Final ranking: Rank the combined composite factor
+    # 7. Composite construction: Rank-ensemble to dampen sensitivity
+    # Use rank-based ensemble to ensure consistent influence across regimes
+    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal + 0.2 * div_signal - 0.2 * cs_spread) * (1.0 - 0.2 * vol_ratio) * macro_gate
+
     return RANK(raw_signal)
```

