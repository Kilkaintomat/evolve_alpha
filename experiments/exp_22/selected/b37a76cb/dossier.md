# Фактор `b37a76cb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    
    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
    gap = (o / SHIFT(c, 1)) - 1.0
    # Gap persistence metric: condition the gap signal on market regime
    gap_regime = TS_CORR(gap, mkt_ret, 20)
    gap_signal = gap * gap_regime
    
    # 2. Structural Trend Strength Filter: identify periods of price discovery
    trend_strength = RSQUARE_T(adj_c, 22)
    
    # 3. Microstructure: Amihud-lite liquidity proxy to differentiate from pure momentum
    # capture the turnover per unit return as a measure of friction
    amihud = val / (ret.abs() + 1e-4)
    
    # 4. Momentum Component: 60-day price change
    mom = (adj_c - SHIFT(adj_c, 60)) / SHIFT(adj_c, 60)
    
    # 5. Composite signal generation
    # Boost the conditional gap signal (policy_bias) and normalize via RANK
    raw_signal = (2.0 * RANK(gap_signal)) + RANK(mom) + RANK(trend_strength) - (0.5 * RANK(amihud))
    
    # 6. Smoothing with 10-bar EMA to reduce turnover costs (turnover_optimization)
    smoothed_signal = EMA(raw_signal, 10)
    
    # Final normalization to output a continuous cross-sectional factor
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0577 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2123 | она же до штрафа за оборот |
| `rank_ic` | +0.0121 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9169 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1360 | RankICIR на окне допуска |
| `sharpe_val` | +1.0259 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1167 | Calmar там же |
| `mdd_val` | +0.3659 | максимальная просадка там же |
| `b2_sharpe` | +2.2883 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4260 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0528 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.8251 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9498 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`add72ed2`; explore=`626f90d2`; inspirations=`2d829e38`, `2e7d0e0a`

## Why this mutation
I am introducing an Amihud-inspired illiquidity measure to differentiate the mechanism from pure momentum and address the negative Martin ratio by filtering for stability. The EMA window is increased to reduce turnover as identified in the insights, and the gap signal is boosted to improve market-tail exploitation.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [policy_bias]

## Concrete changes from the parent
1. **Increased EMA window for smoothing to 10 bars and introduced an Amihud-style illiquidity proxy (turnover / abs(ret)).** — Increasing the smoothing window reduces high signal churn (high turnover costs), while the illiquidity proxy adds structural information distinct from pure price action, helping differentiate the factor's strategy.
2. **Re-weighted components to prioritize the conditional gap signal.** — Increasing the influence of the regime-conditioned gap (gap * TS_CORR(gap, mkt, 20)) allows the model to better exploit the market-tail behavior that is a known source of alpha in this liquid universe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b37a76cb` | 12 | evolved | +1.0577 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/add72ed2.py
+++ child/b37a76cb.py
@@ -1,43 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid').replace(0, 1e-6)
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
-    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
-
-    # 2. Overnight Gap with Regime Conditioning (Persistence)
-    # Check if the gap aligns with the market regime to filter structural alpha
+    
+    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
     gap = (o / SHIFT(c, 1)) - 1.0
-    gap_persistence = TS_CORR(gap, mkt, 20)
-    gap_signal = gap * gap_persistence
-
-    # 3. Microstructure: Normalized Parkinson volatility
-    # Captured as ZSCORE to keep the signal within a standard range
-    parkinson_vol = ZSCORE(np.log(h / l)**2)
-
-    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
-    # This captures potential FX sensitivity in the broader Russian market
-    macro_trend = SLOPE_T(usdrub, 22)
-
-    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
-    # Each component is ranked independently to prevent outlier dominance
-    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
+    # Gap persistence metric: condition the gap signal on market regime
+    gap_regime = TS_CORR(gap, mkt_ret, 20)
+    gap_signal = gap * gap_regime
     
-    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
-    tilted_signal = raw_signal * RANK(macro_trend)
-
-    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
-    # Reducing the window helps capture alpha faster while limiting excessive churn
-    return EMA(tilted_signal, 4)+    # 2. Structural Trend Strength Filter: identify periods of price discovery
+    trend_strength = RSQUARE_T(adj_c, 22)
+    
+    # 3. Microstructure: Amihud-lite liquidity proxy to differentiate from pure momentum
+    # capture the turnover per unit return as a measure of friction
+    amihud = val / (ret.abs() + 1e-4)
+    
+    # 4. Momentum Component: 60-day price change
+    mom = (adj_c - SHIFT(adj_c, 60)) / SHIFT(adj_c, 60)
+    
+    # 5. Composite signal generation
+    # Boost the conditional gap signal (policy_bias) and normalize via RANK
+    raw_signal = (2.0 * RANK(gap_signal)) + RANK(mom) + RANK(trend_strength) - (0.5 * RANK(amihud))
+    
+    # 6. Smoothing with 10-bar EMA to reduce turnover costs (turnover_optimization)
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # Final normalization to output a continuous cross-sectional factor
+    return ZSCORE(smoothed_signal)
```

