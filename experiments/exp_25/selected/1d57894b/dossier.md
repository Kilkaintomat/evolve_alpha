# Фактор `1d57894b` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price, volume, and return data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: deviation from VWAP represents liquidity imbalance
    # Normalize by price to get unit-independent pressure signal
    pressure = (c - v) / c
    
    # 2. Path quality: normalize by 20-bar rolling volatility
    # This penalizes highly volatile, noisy names which lead to large drawdowns
    pressure_adj = pressure / TS_STD(r, 20).replace(0, 1.0)
    
    # 3. Short-term reversal: add 5-day momentum-flip component
    # Helps offset the potential noise in raw pressure metrics
    reversal = -1.0 * (r.rolling(5).apply(lambda x: (x.iloc[-1] / x.iloc[0]) - 1.0))
    
    # 4. Integrate signals: Combine pressure of price-VWAP and reversal
    # Use a weighted blend to maintain style orthogonality
    combined_signal = ZSCORE(pressure_adj) + 0.5 * ZSCORE(reversal)
    
    # 5. Smoothing: Apply moderate EMA to stabilize rankings
    # This balances the decay horizon (too-slow vs too-fast) to maintain signal edge
    smoothed_signal = EMA(combined_signal, 20)
    
    # Return the ranked cross-sectional factor
    # Force ZSCORE to ensure distribution consistency across the cross-section
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3733 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.2824 | она же до штрафа за оборот |
| `rank_ic` | +0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6358 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2178 | RankICIR на окне допуска |
| `sharpe_val` | +0.6264 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7662 | Calmar там же |
| `mdd_val` | +0.3535 | максимальная просадка там же |
| `b2_sharpe` | +1.0665 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1514 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0457 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.3688 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9503 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1c9447fc`; explore=`83e13785`; inspirations=`b0bd85d0`, `1c84d2e1`

## Why this mutation
The current signal suffers from high turnover and noise due to reliance on a simple VWAP-deviation. By integrating a volatility-scaled microstructure pressure component along with a short-term delta-return reversal, we transform the signal into a more stable and cross-sectionally consistent alpha factor that addresses both the high autocorrelation and the noise-driven turnover penalty.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated a rolling volatility divisor for price-pressure signals and added a 5-day return reversal component.** — Normalizing by volatility reduces the influence of high-volatility, noisy stocks on the signal. The short-term delta reversal complements the long-horizon VWAP-pressure, creating a more balanced signal that captures both microstructure exhaustion and mean reversion.
2. **Replaced the simple 60-bar EMA with a more robust cross-sectional ZSCORE normalization before final ranking.** — ZSCORE forcing improves cross-sectional consistency and reduces the impact of outliers in the price-pressure calculation, which stabilizes the factor's ranking and helps control the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1d57894b` | 3 | evolved | -2.3733 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1c9447fc` | 2 | evolved | -0.6477 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ec3b8894` | 1 | seed | -2.7766 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1c9447fc.py
+++ child/1d57894b.py
@@ -1,22 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK
+from helper import EMA, RANK, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking the required price and volume fields to wide format
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # Calculate price deviation from VWAP as a signal of intraday pressure
-    # A positive deviation suggests exhaustion or overextension, negative suggests accumulation
-    price_pressure = (close / vwap) - 1.0
-
-    # Normalize the pressure signal using a rolling window to account for liquidity differences
-    # We use turnover as a conditioning factor to weight the signal by market interest
-    smoothed_turnover = DECAYLINEAR(turnover, 20)
-    signal = price_pressure * smoothed_turnover
-
-    # Apply cross-sectional ranking to produce the final alpha factor
-    # Ranking ensures the signal is beta-neutralized in the cross-section and robust to scale
-    return RANK(signal)+    # Extract primary price, volume, and return data
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    
+    # 1. Microstructure pressure: deviation from VWAP represents liquidity imbalance
+    # Normalize by price to get unit-independent pressure signal
+    pressure = (c - v) / c
+    
+    # 2. Path quality: normalize by 20-bar rolling volatility
+    # This penalizes highly volatile, noisy names which lead to large drawdowns
+    pressure_adj = pressure / TS_STD(r, 20).replace(0, 1.0)
+    
+    # 3. Short-term reversal: add 5-day momentum-flip component
+    # Helps offset the potential noise in raw pressure metrics
+    reversal = -1.0 * (r.rolling(5).apply(lambda x: (x.iloc[-1] / x.iloc[0]) - 1.0))
+    
+    # 4. Integrate signals: Combine pressure of price-VWAP and reversal
+    # Use a weighted blend to maintain style orthogonality
+    combined_signal = ZSCORE(pressure_adj) + 0.5 * ZSCORE(reversal)
+    
+    # 5. Smoothing: Apply moderate EMA to stabilize rankings
+    # This balances the decay horizon (too-slow vs too-fast) to maintain signal edge
+    smoothed_signal = EMA(combined_signal, 20)
+    
+    # Return the ranked cross-sectional factor
+    # Force ZSCORE to ensure distribution consistency across the cross-section
+    return RANK(ZSCORE(smoothed_signal))
```

