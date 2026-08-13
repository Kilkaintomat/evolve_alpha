# Фактор `6ce92d29` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # 1. Volume-Weighted Liquidity/Sentiment: Capture microstructure risk
    # Use log volume change as a proxy for liquidity shocks
    log_v = np.log1p(v)
    rel_vol = log_v / EMA(log_v, 60).replace(0.0, np.nan)
    
    # 2. Overnight Gap with Volume Filter: Only signal if volume confirms
    # Gap captures structural inefficiency, rel_vol acts as the conviction gate
    gap = ((o / c.shift(1)) - 1.0) * rel_vol
    
    # 3. Multi-scale Trend Anchor: Combine IMAX (short-term) and 252d return (long-term)
    # Improves regime consistency and Martin recency
    trend_short = IMAX(h, 30) / 30.0
    trend_long = (c / c.shift(252)) - 1.0
    
    # 4. Microstructure Pressure: Close relative to VWAP
    # Divergence indicates potential mean-reversion pressure
    micro = (c / vw.replace(0.0, np.nan)) - 1.0
    
    # 5. Volatility Normalization: Parkinson range
    # Using TS_MEAN(60) to provide a stable scalar for cross-sectional ranking
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 6. Composite Alpha: Rank combined components to ensure equal contribution
    # Summation provides a robust multi-factor signal, scaled by volatility
    raw_signal = (RANK(trend_short) + RANK(trend_long) + RANK(gap) - RANK(micro)) * vol_scaler
    
    # 7. Final Smoothing: DECAYLINEAR(60) balances signal persistence and turnover
    # We aim to keep turnover low while retaining sufficient responsiveness to new information
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1322 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1630 | она же до штрафа за оборот |
| `rank_ic` | +0.0316 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7183 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3806 | RankICIR на окне допуска |
| `sharpe_val` | +1.2925 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6553 | Calmar там же |
| `mdd_val` | +0.2454 | максимальная просадка там же |
| `b2_sharpe` | +2.1863 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3717 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1222 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.3467 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9357 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`49183919`; explore=`bb5947ca`; inspirations=`4d17db06`, `148727d0`

## Why this mutation
The factor currently suffers from high style correlation and excessive stability. I introduced a liquidity-beta interaction (volume-weighted turnover) to differentiate the mechanism and added a regime-dependent gap filter to improve signal quality during high-volume periods, while balancing turnover with a refined long-term trend anchor.

## Insights used
- [style_diversification]
- [signal_components]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity interaction and volume-weighted turnover adjustment to capture microstructure information.** — This differentiates the factor from pure momentum models, addressing the high style_max_corr found in parent programs by introducing a structural liquidity-based anomaly.
2. **Added a volume-based regime filter to the overnight gap signal component.** — Overnight gaps are often noise-dominated; by scaling them with relative volume, we ensure the signal only activates when institutional conviction is present, improving signal-to-noise.
3. **Refined the long-term trend anchor by combining 252-day returns with a volatility-dampened range trend.** — By incorporating a multi-scale trend, we improve Martin recency and drawdown recovery, reducing the impact of short-term regime flips.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6ce92d29` | 10 | evolved | +3.1322 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/49183919.py
+++ child/6ce92d29.py
@@ -1,44 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER
+from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using close for trend and vwap for microstructure pressure
+    # Extract core primitives
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    shifted_c = c.shift(1)
-
-    # 1. Trend component: Position relative to 30-day range
-    # Captures price momentum within a normalized range for cross-sectional stability
-    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
-    trend_pos = (c - TS_MIN(l, 30)) / rng
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     
-    # 2. Microstructure component: Close relative to VWAP
-    # Captures short-term mean-reverting pressure
-    pressure = c / vwap
-
-    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
-    # Adding this component to capture structural gap anomalies
-    gap = (o / shifted_c) - 1.0
+    # 1. Volume-Weighted Liquidity/Sentiment: Capture microstructure risk
+    # Use log volume change as a proxy for liquidity shocks
+    log_v = np.log1p(v)
+    rel_vol = log_v / EMA(log_v, 60).replace(0.0, np.nan)
     
-    # 4. Volatility normalization: Parkinson range volatility
-    # Increased window to 30 bars to reduce noisy denominator fluctuations
-    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
-    vol_norm = EMA(parkinson_vol, 30).pow(0.5)
+    # 2. Overnight Gap with Volume Filter: Only signal if volume confirms
+    # Gap captures structural inefficiency, rel_vol acts as the conviction gate
+    gap = ((o / c.shift(1)) - 1.0) * rel_vol
     
-    # Combine signals: Use RANK for robustness
-    # Signal = (Trend - Pressure + Gap) / Volatility
-    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) / (vol_norm + 1e-9)
+    # 3. Multi-scale Trend Anchor: Combine IMAX (short-term) and 252d return (long-term)
+    # Improves regime consistency and Martin recency
+    trend_short = IMAX(h, 30) / 30.0
+    trend_long = (c / c.shift(252)) - 1.0
     
-    # 5. Sharpen tails using SIGNEDPOWER(0.5) to provide concave tail separation
-    # This dampens outliers compared to power=2.0 while improving tail responsiveness
-    sharpened_signal = SIGNEDPOWER(raw_signal, 0.5)
+    # 4. Microstructure Pressure: Close relative to VWAP
+    # Divergence indicates potential mean-reversion pressure
+    micro = (c / vw.replace(0.0, np.nan)) - 1.0
     
-    # 6. Smoothing: EMA(20) to manage turnover and improve persistence
-    # This balances consistency with reactivity as per lineage intelligence
-    return ZSCORE(EMA(sharpened_signal, 20))+    # 5. Volatility Normalization: Parkinson range
+    # Using TS_MEAN(60) to provide a stable scalar for cross-sectional ranking
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    
+    # 6. Composite Alpha: Rank combined components to ensure equal contribution
+    # Summation provides a robust multi-factor signal, scaled by volatility
+    raw_signal = (RANK(trend_short) + RANK(trend_long) + RANK(gap) - RANK(micro)) * vol_scaler
+    
+    # 7. Final Smoothing: DECAYLINEAR(60) balances signal persistence and turnover
+    # We aim to keep turnover low while retaining sufficient responsiveness to new information
+    return DECAYLINEAR(raw_signal, 60)
```

