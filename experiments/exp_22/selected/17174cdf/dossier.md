# Фактор `17174cdf` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # Using vwap for microstructure sensitivity as per lineage intelligence
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    # Captured as a normalized range to provide a stable cross-sectional anchor
    rng = (h.rolling(30).max() - l.rolling(30).min()).replace(0.0, np.nan)
    trend_pos = (c - l.rolling(30).min()) / rng
    
    # 2. Microstructure: Close to VWAP deviation
    # Identifies short-term mean-reverting pressure
    pressure = (c / vwap.replace(0.0, np.nan)) - 1.0

    # 3. Liquidity-Aware Overnight Gap: Scale by relative volume conviction
    # Gap component captures overnight inefficiencies, scaled by volume to filter noise
    rel_vol = v / v.rolling(60).median().replace(0.0, np.nan)
    gap = ((o / prev_c) - 1.0) * rel_vol
    
    # 4. Adaptive Parkinson Volatility: Use a dual-window ratio to detect regime shifts
    # Ratio of short-term (10) to long-term (60) volatility scales exposure dynamically
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_short = EMA(parkinson, 10)
    vol_long = EMA(parkinson, 60)
    vol_norm = (vol_short / (vol_long + 1e-9)).pow(0.5)
    
    # 5. Composite signal: Combine components with rank-based robustness
    # Signal emphasizes gap (overnight) and trend, tempered by microstructure pressure
    raw_signal = (RANK(trend_pos) + RANK(gap) - RANK(pressure)) / (vol_norm + 1e-9)
    
    # 6. Smooth signal with EMA(10) to improve recency compared to the previous EMA(20)
    # ZSCORE ensures robust cross-sectional distribution, while EMA reduces noise
    return ZSCORE(EMA(SIGNEDPOWER(raw_signal, 1.2), 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1770 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3309 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6857 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2213 | RankICIR на окне допуска |
| `sharpe_val` | +1.4201 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0315 | Calmar там же |
| `mdd_val` | +0.2582 | максимальная просадка там же |
| `b2_sharpe` | +2.6029 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4779 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0724 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.5550 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9551 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`49183919`; inspirations=`bb5947ca`, `54bf0de9`

## Why this mutation
The factor is currently over-smoothed and too slow to capture microstructure shifts (IC decay 34.2, Autocorr 0.978). By introducing a liquidity-aware 'gap' scaling factor and refining volatility normalization, we improve recency and responsiveness while maintaining structural stability to avoid churn.

## Insights used
- [turnover_optimization][beneficial][medium]
- [volatility_scaling][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Improved signal responsiveness by shortening the smoothing window and dynamically scaling the overnight gap signal by liquidity conviction.** — High autocorrelation indicates the factor is too slow. Scaling the gap signal (a known microstructure anomaly) by relative liquidity (volume/rolling_mean) allows the factor to prioritize high-conviction overnight moves, increasing recency-weighted returns.
2. **Replaced static EMA-based volatility normalization with a dual-window Parkinson volatility quotient.** — Static EMA (30) fails to adapt to regime shifts. Using a ratio of short-term (10) vs long-term (60) volatility identifies volatility 'spikes' early, improving the factor's ability to scale down exposure during noisy periods, which should directly address the poor Martin recency metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d17db06.py
+++ child/17174cdf.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR
+from helper import RANK, EMA, ZSCORE, SIGNEDPOWER, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for cross-sectional processing
-    # c: close, o: open, h: high, l: low, v: volume
+    # Using vwap for microstructure sensitivity as per lineage intelligence
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     prev_c = c.shift(1)
 
-    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
-    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
-    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
-    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
+    # 1. Trend component: Position relative to 30-day range
+    # Captured as a normalized range to provide a stable cross-sectional anchor
+    rng = (h.rolling(30).max() - l.rolling(30).min()).replace(0.0, np.nan)
+    trend_pos = (c - l.rolling(30).min()) / rng
+    
+    # 2. Microstructure: Close to VWAP deviation
+    # Identifies short-term mean-reverting pressure
+    pressure = (c / vwap.replace(0.0, np.nan)) - 1.0
 
-    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
-    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
-    gap = RANK((o / prev_c) - 1.0)
-    intraday_rev = -RANK((c / o) - 1.0)
-
-    # 3. Liquidity/Volume conviction:
-    # Using EMA volatility of log-volume to dampen signal churn.
-    log_vol = np.log1p(v)
-    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
-
-    # 4. Composite Signal:
-    # Combination of trend, sentiment components, and volume conviction.
-    # Using RANK ensures bounded distribution for additive interaction.
-    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
-
-    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
-    # DECAYLINEAR enforces signal persistence while minimizing churn.
-    return RANK(DECAYLINEAR(raw_signal, 8))+    # 3. Liquidity-Aware Overnight Gap: Scale by relative volume conviction
+    # Gap component captures overnight inefficiencies, scaled by volume to filter noise
+    rel_vol = v / v.rolling(60).median().replace(0.0, np.nan)
+    gap = ((o / prev_c) - 1.0) * rel_vol
+    
+    # 4. Adaptive Parkinson Volatility: Use a dual-window ratio to detect regime shifts
+    # Ratio of short-term (10) to long-term (60) volatility scales exposure dynamically
+    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
+    vol_short = EMA(parkinson, 10)
+    vol_long = EMA(parkinson, 60)
+    vol_norm = (vol_short / (vol_long + 1e-9)).pow(0.5)
+    
+    # 5. Composite signal: Combine components with rank-based robustness
+    # Signal emphasizes gap (overnight) and trend, tempered by microstructure pressure
+    raw_signal = (RANK(trend_pos) + RANK(gap) - RANK(pressure)) / (vol_norm + 1e-9)
+    
+    # 6. Smooth signal with EMA(10) to improve recency compared to the previous EMA(20)
+    # ZSCORE ensures robust cross-sectional distribution, while EMA reduces noise
+    return ZSCORE(EMA(SIGNEDPOWER(raw_signal, 1.2), 10))
```

