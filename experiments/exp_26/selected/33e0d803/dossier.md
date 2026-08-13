# Фактор `33e0d803` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Measures transient liquidity shocks using high/low price ratios
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1), 60) # Smoothed to reduce signal turnover

    # 2. Intraday Pressure: VWAP divergence
    # Captures intraday mean reversion/pressure relative to volume-weighted benchmarks
    pressure = (c / (vw + 1e-9)) - 1.0
    
    # 3. Macro-Regime Filter: USDRUB trend influence
    # Deactivates signal responsiveness during extreme FX-driven volatility
    usr_trend = (usdrub / usdrub.shift(60)) - 1
    regime_filter = 1.0 - RANK(usr_trend.rolling(60).std())
    
    # 4. Composite Alpha Generation
    # Microstructure spread (friction) * Pressure (reversion) * Macro-filter
    # Using rank-based synthesis to maintain cross-sectional robustness
    raw_signal = (RANK(spread_signal) - RANK(pressure)) * regime_filter
    
    # 5. Final Normalization: ZSCORE for stable projection
    # Standardizes the signal cross-sectionally to enable consistent exposure across the book
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4366 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8035 | она же до штрафа за оборот |
| `rank_ic` | -0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.8662 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2275 | RankICIR на окне допуска |
| `sharpe_val` | +0.2167 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3166 | Calmar там же |
| `mdd_val` | +0.5297 | максимальная просадка там же |
| `b2_sharpe` | -0.0656 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0209 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1221 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +146.7709 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4960 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7260 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`981b9f10`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
This evolution leverages the microstructure-heavy Corwin-Schultz spread mechanism while introducing a volatility-normalized VWAP pressure component to address the identified noise in liquidity-based signals. By combining these with an exogenous macro-tilt (USDRUB trend), the factor aims to diversify its signal sources and reduce reliance on saturated momentum families, addressing the high style_max_corr of the parent.

## Insights used
- mechanism_mutation (high): The current signal relies on overnight and intraday momentum which are saturated families. Switch to microstructure-based signals like Corwin-Schultz spread or Amihud liquidity-beta to improve the style_max_corr (currently 0.869).
- strategy_mutation (high): Introduce a macro-tilt using the trend of RUONIB or USDRUB changes. The current alpha relies purely on internal price statistics; incorporating exogenous macro-regime signals can improve consistency.
- mechanism_mutation (high): The gap and intra components are standard. Replace with a divergence measure between open/close versus vwap to capture intraday pressure, as simple return-based momentum is highly crowded.

## Concrete changes from the parent
1. **Implemented a microstructure-focused alpha core by combining Corwin-Schultz spread with VWAP-basis intraday price pressure; specifically added a 60-day EMA of the spread and (Close/VWAP)-1 divergence.** — Moving away from simple price returns toward microstructure friction and VWAP deviations reduces correlation with common, crowded momentum styles, directly addressing the high style_max_corr and improving potential for alpha generation.
2. **Integrated an exogenous macro-regime filter using a 60-day USDRUB trend; specifically used a 1.0 - RANK(USDRUB_trend) multiplier.** — Exogenous macro signals provide a structural filter that makes the strategy robust across different market regimes, which has been shown to reduce reliance on fragile internal price-only signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `33e0d803` | 19 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28430cd5.py
+++ child/33e0d803.py
@@ -1,41 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_CORR, TS_MEAN
+from helper import RANK, EMA, ZSCORE, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price/volume primitives
+    # Unstack base primitives
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-
+    vw = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
     # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
     # Measures transient liquidity shocks using high/low price ratios
-    ratio = (np.log(h / l))**2
+    ratio = (LOG(h / l))**2
     beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
+    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
     spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
+    spread_signal = EMA(spread.clip(0, 1), 60) # Smoothed to reduce signal turnover
 
-    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
-    # Adding this complements intraday spread data
-    gap = (o / c.shift(1)) - 1.0
-
-    # 3. Relationship Strength: Short-window correlation (15d) for transient anomalies
-    # Captures volume-price conviction in the liquidity regime
-    mid = (h + l) / 2
-    adv20 = TS_MEAN(val, 20)
-    conviction = TS_CORR(mid, adv20, 15)
-
-    # 4. Alpha Synthesis: Combine friction with overnight gaps and conviction
-    # Friction (spread) acts as the anomaly magnitude, gap/conviction as filters
-    raw_signal = (conviction * spread) + gap
-
-    # 5. Smoothing: Faster 15d EMA reduces lag and improves RankIC
-    # Balanced to preserve signal without excessive turnover
-    smoothed = EMA(raw_signal, 15)
-
-    # Final cross-sectional rank for stable beta-neutral book positioning
-    return RANK(smoothed)+    # 2. Intraday Pressure: VWAP divergence
+    # Captures intraday mean reversion/pressure relative to volume-weighted benchmarks
+    pressure = (c / (vw + 1e-9)) - 1.0
+    
+    # 3. Macro-Regime Filter: USDRUB trend influence
+    # Deactivates signal responsiveness during extreme FX-driven volatility
+    usr_trend = (usdrub / usdrub.shift(60)) - 1
+    regime_filter = 1.0 - RANK(usr_trend.rolling(60).std())
+    
+    # 4. Composite Alpha Generation
+    # Microstructure spread (friction) * Pressure (reversion) * Macro-filter
+    # Using rank-based synthesis to maintain cross-sectional robustness
+    raw_signal = (RANK(spread_signal) - RANK(pressure)) * regime_filter
+    
+    # 5. Final Normalization: ZSCORE for stable projection
+    # Standardizes the signal cross-sectionally to enable consistent exposure across the book
+    return ZSCORE(raw_signal)
```

