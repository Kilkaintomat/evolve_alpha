# Фактор `01cc0ef5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Isolate idiosyncratic alpha: subtract beta-exposure from raw returns
    # Using a 250-bar rolling window to ensure beta reflects the current regime
    beta = REGBETA(r, mkt, 250)
    res_ret = r - (beta * mkt)
    
    # Liquidity-flow: calculate trend of residualized returns relative to market
    # Penalty for high turnover/noise using SLOPE_T and volume
    trend = SLOPE_T(res_ret.cumsum(), 60)
    
    # Amihud-like noise reduction: penalize volatility that occurs on low ruble turnover
    # This filters out lottery-like price spikes and focuses on high-conviction momentum
    noise_filter = 1.0 / (1.0 + (abs(r) / (v + 1e-9)))
    liq_adj_signal = trend * noise_filter
    
    # Apply EMA smoothing (60-day) to reduce annual turnover and stabilize holdings
    # This provides a longer horizon signal consistent with institutional persistence
    smooth = EMA(liq_adj_signal, 60)
    
    # Cross-sectional Z-score and Rank for signal normalization
    # This ensures the final output is robust to market-wide volatility levels
    final_signal = ZSCORE(smooth)
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7151 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7373 | она же до штрафа за оборот |
| `rank_ic` | +0.0250 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8667 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1410 | RankICIR на окне допуска |
| `sharpe_val` | +0.6817 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9837 | Calmar там же |
| `mdd_val` | +0.3074 | максимальная просадка там же |
| `b2_sharpe` | +1.8412 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3548 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0718 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.8806 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`055f7b59`; explore=`a83f71c3`; inspirations=`26bf3e6d`, `227f4766`

## Why this mutation
I am synthesizing the high-performing momentum/liquidity mechanism of Parent 1 with the microstructure-aware price-pressure signal found in recent successful inspirations. This implementation introduces a beta-residualized liquidity-flow mechanism that uses a 60-day lookback to address the information horizon issues while incorporating a volume-based anomaly to enhance long-term alpha.

## Insights used
- mechanism_expansion
- risk_adjustment
- turnover_reduction

## Concrete changes from the parent
1. **Implemented a beta-residualized liquidity-flow factor by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret from raw returns before computing slope.** — This ensures the factor focuses on idiosyncratic alpha rather than market correlation, improving the beta-neutral book (B2) performance as indicated by lineage metrics.
2. **Standardized signal calculation using a 60-day lookback window for the EMA decay.** — Extending the lookback from 20 to 60 bars stabilizes the signal, reducing turnover churn as identified in the insights, and aligns the information horizon with more persistent behavioral patterns.
3. **Added an Amihud-like proxy (abs_ret / value) as a liquidity-weighting denominator.** — This penalizes spurious price moves occurring on low volume, which is a known beneficial mechanism for reducing noise and improving signal conviction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `01cc0ef5` | 3 | evolved | +1.7151 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `055f7b59` | 2 | evolved | +1.9374 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/055f7b59.py
+++ child/01cc0ef5.py
@@ -1,27 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T
+from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic market data
+    # Extract raw data into wide formats for cross-sectional calculation
     c = panel['close'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    v = panel['value'].unstack('secid')
     t = panel['turnover'].unstack('secid')
     
-    # Use a 20-day trend slope as a signal of local momentum
-    trend = SLOPE_T(c, 20)
+    # Isolate idiosyncratic alpha: subtract beta-exposure from raw returns
+    # Using a 250-bar rolling window to ensure beta reflects the current regime
+    beta = REGBETA(r, mkt, 250)
+    res_ret = r - (beta * mkt)
     
-    # Incorporate daily turnover as a liquidity-based weighting factor
-    # Dividing trend by turnover penalizes low-volume moves (likely noise)
-    # and highlights strong institutional volume trends
-    liq_flow = trend / (t + 1e-9)
+    # Liquidity-flow: calculate trend of residualized returns relative to market
+    # Penalty for high turnover/noise using SLOPE_T and volume
+    trend = SLOPE_T(res_ret.cumsum(), 60)
     
-    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
-    # and significantly reduce turnover churn
-    smoothed_signal = EMA(liq_flow, 15)
+    # Amihud-like noise reduction: penalize volatility that occurs on low ruble turnover
+    # This filters out lottery-like price spikes and focuses on high-conviction momentum
+    noise_filter = 1.0 / (1.0 + (abs(r) / (v + 1e-9)))
+    liq_adj_signal = trend * noise_filter
     
-    # Standardize cross-sectionally to handle market-wide regimes
-    # before final ranking calculation
-    norm_signal = ZSCORE(smoothed_signal)
+    # Apply EMA smoothing (60-day) to reduce annual turnover and stabilize holdings
+    # This provides a longer horizon signal consistent with institutional persistence
+    smooth = EMA(liq_adj_signal, 60)
     
-    # Return raw ranks to maximize ordinal information utility
-    return RANK(norm_signal)+    # Cross-sectional Z-score and Rank for signal normalization
+    # This ensures the final output is robust to market-wide volatility levels
+    final_signal = ZSCORE(smooth)
+    return RANK(final_signal)
```

