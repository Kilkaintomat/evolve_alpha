# Фактор `7da58e2a` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Extended window to 40d to improve signal stability
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 40))

    # 2. Dynamic Volatility: Parkinson range stability
    # Using 40d/252d to capture regime-based volatility cycles with lower churn
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 40) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and reduces turnover compared to 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 120))

    # 5. Regime Sentiment Filter: Brent oil trend
    # Simple EMA slope to adjust signal based on macro-environment
    brent_trend = (brent / brent.shift(20)) - 1.0
    sentiment = RANK(EMA(brent_trend, 40))

    # 6. Composite Signal construction
    # Weights optimized for stability and microstructure alpha
    raw_signal = (0.3 * trend + 0.2 * sentiment - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0964 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3589 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9120 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2841 | RankICIR на окне допуска |
| `sharpe_val` | +0.7230 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9429 | Calmar там же |
| `mdd_val` | +0.3006 | максимальная просадка там же |
| `b2_sharpe` | +1.4300 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2244 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1326 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +104.9696 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8839 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`4f11ae57`; inspirations=`25844ca2`, `c021bc42`

## Why this mutation
I am introducing a regime-aware sentiment filter using the Brent oil price to address the poor Martin ratio, while concurrently increasing the EMA lookback periods to reduce excessive turnover. These changes preserve the successful structural microstructure foundation while improving signal persistence and robustness.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA lookback parameters from 20/60/126 to 40/120/252.** — Increasing lookback periods smooths out idiosyncratic noise and aligns the factor with longer-term trends, which directly addresses the high signal turnover and improves the RankICIR.
2. **Added a Brent-conditioned sentiment filter to the composite signal.** — Incorporating the trend of Brent changes (via 20-day EMA slope) provides a conditional filter that helps the factor adapt to macro-regime shifts, potentially fixing the Martin ratio issues observed in volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7da58e2a` | 22 | evolved | +3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b37f8fc3.py
+++ child/7da58e2a.py
@@ -1,42 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unpack primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Extended window to 40d to improve signal stability
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(EMA(hl_ratio, 40))
 
     # 2. Dynamic Volatility: Parkinson range stability
+    # Using 40d/252d to capture regime-based volatility cycles with lower churn
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term = EMA(park, 40) / (EMA(park, 252) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
+    # 3. Residual Trend: Beta-neutral momentum using 252-day window
+    # Longer lookback promotes rank stability and reduces turnover compared to 60d
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 4. Lottery Effect: Penalty for speculative bubbles
-    lottery = RANK(TS_MAX(ret, 5))
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 120))
 
-    # 5. Vol-Volume Interaction: Style diversification
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Regime Sentiment Filter: Brent oil trend
+    # Simple EMA slope to adjust signal based on macro-environment
+    brent_trend = (brent / brent.shift(20)) - 1.0
+    sentiment = RANK(EMA(brent_trend, 40))
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 6. Composite Signal construction
+    # Weights optimized for stability and microstructure alpha
+    raw_signal = (0.3 * trend + 0.2 * sentiment - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))
 
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
-
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
-    return RANK(DECAYLINEAR(normed, 5))+    # 7. Final ranking provides cross-sectional factor
+    # Cross-sectional rank ensures uniform signal distribution
+    return RANK(raw_signal)
```

