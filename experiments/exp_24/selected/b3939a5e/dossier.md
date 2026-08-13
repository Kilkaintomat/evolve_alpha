# Фактор `b3939a5e` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map raw primitives; using unstack for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Price Pressure: Combine intraday VWAP deviation and overnight gap info
    # Overnight gap captures discontinuous information, reducing intraday VWAP bias
    intraday_pressure = (c / vwap) - 1
    overnight_gap = (c / o.shift(1)) - 1
    # Non-linear amplification via SIGNEDPOWER during high-vol volatility regimes
    pressure = SIGNEDPOWER(intraday_pressure + 0.5 * overnight_gap, 1.5)

    # 2. Volatility Normalization: Parkinson range with 60-bar lookback for regime stability
    # Parkinson range is more robust to intraday noise than simple standard deviations
    vol_norm = (high / low).rolling(60, min_periods=20).mean()

    # 3. Liquidity Anomaly: Scaled turnover proxy captures intensity of liquidity traps
    liq_risk = turnover / (vol_norm + 1e-9)

    # 4. Integrate components: Signal scales with pressure, moderated by liquidity risk
    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))

    # 5. Smoothing & Ranking: Reduce churn to hit 10x target with 126-day decay
    # 126-bar decay is a sweet spot for maintaining recency while lowering annual turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # Return final cross-sectional rank for stable long-only book construction
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9608 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0133 | она же до штрафа за оборот |
| `rank_ic` | +0.0212 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9230 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1977 | RankICIR на окне допуска |
| `sharpe_val` | +0.2572 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5027 | Calmar там же |
| `mdd_val` | +0.3559 | максимальная просадка там же |
| `b2_sharpe` | -0.0910 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0189 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0717 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.0083 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9932 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9622 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`055f7b59`; explore=`f845bf86`; inspirations=`26bf3e6d`, `a038b5ed`

## Why this mutation
The signal structure is preserved to leverage the successful liquidity-risk mechanism while introducing an overnight gap component and non-linear pressure amplification to decouple from pure VWAP-reversal style correlation. This addresses the high signal-turnover and low RankICIR by adding microstructure depth and stabilizing the denominator with a longer volatility lookback.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_refinement][beneficial][medium]
- [indicator_combination][beneficial][low]

## Concrete changes from the parent
1. **Integrated an overnight gap component and non-linear pressure amplification.** — Adding (close/open.shift(1)-1) captures discontinuous overnight information not present in intraday VWAP, while SIGNEDPOWER on price-pressure amplifies signals during high-volatility regimes where mean reversion is more pronounced.
2. **Shortened the primary smoothing window and stabilized the volatility normalizer.** — Reduced the DECAYLINEAR window to 126 bars to improve signal reactivity and turnover, and moved the Parkinson volatility window to 60 bars to reduce noise in the liq_risk denominator.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b3939a5e` | 4 | evolved | +2.9608 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `055f7b59` | 2 | evolved | +1.9374 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/055f7b59.py
+++ child/b3939a5e.py
@@ -1,27 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T
+import numpy as np
+from helper import DECAYLINEAR, RANK, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic market data
+    # Map raw primitives; using unstack for efficient cross-sectional calculation
     c = panel['close'].unstack('secid')
-    t = panel['turnover'].unstack('secid')
-    
-    # Use a 20-day trend slope as a signal of local momentum
-    trend = SLOPE_T(c, 20)
-    
-    # Incorporate daily turnover as a liquidity-based weighting factor
-    # Dividing trend by turnover penalizes low-volume moves (likely noise)
-    # and highlights strong institutional volume trends
-    liq_flow = trend / (t + 1e-9)
-    
-    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
-    # and significantly reduce turnover churn
-    smoothed_signal = EMA(liq_flow, 15)
-    
-    # Standardize cross-sectionally to handle market-wide regimes
-    # before final ranking calculation
-    norm_signal = ZSCORE(smoothed_signal)
-    
-    # Return raw ranks to maximize ordinal information utility
-    return RANK(norm_signal)+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Price Pressure: Combine intraday VWAP deviation and overnight gap info
+    # Overnight gap captures discontinuous information, reducing intraday VWAP bias
+    intraday_pressure = (c / vwap) - 1
+    overnight_gap = (c / o.shift(1)) - 1
+    # Non-linear amplification via SIGNEDPOWER during high-vol volatility regimes
+    pressure = SIGNEDPOWER(intraday_pressure + 0.5 * overnight_gap, 1.5)
+
+    # 2. Volatility Normalization: Parkinson range with 60-bar lookback for regime stability
+    # Parkinson range is more robust to intraday noise than simple standard deviations
+    vol_norm = (high / low).rolling(60, min_periods=20).mean()
+
+    # 3. Liquidity Anomaly: Scaled turnover proxy captures intensity of liquidity traps
+    liq_risk = turnover / (vol_norm + 1e-9)
+
+    # 4. Integrate components: Signal scales with pressure, moderated by liquidity risk
+    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))
+
+    # 5. Smoothing & Ranking: Reduce churn to hit 10x target with 126-day decay
+    # 126-bar decay is a sweet spot for maintaining recency while lowering annual turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 126)
+
+    # Return final cross-sectional rank for stable long-only book construction
+    return RANK(smoothed_signal)
```

