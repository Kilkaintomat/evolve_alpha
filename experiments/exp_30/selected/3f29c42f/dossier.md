# Фактор `3f29c42f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary raw data for cross-sectional calculations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Price Momentum Component: Gap-based logic (GTJA #187 evolution)
    # Measures if the current day has a stronger upside bias than the previous day
    gap_signal = (h - o).where(o > SHIFT(o, 1), 0.0)
    momentum = TS_SUM(gap_signal, 10)
    
    # 2. Microstructure Component: VWAP-to-Close ratio
    # Captures intraday reversal pressure; if close > vwap, it may suggest short-term exhaustion
    liquidity_signal = (c / vwap) - 1.0
    
    # 3. Combine and smooth to control turnover
    # Combining momentum and liquidity anomalies into a single signal
    raw_signal = momentum + liquidity_signal
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # 4. Cross-sectional normalization for rank-based stability
    # ZSCORE improves the robustness of the ranking against extreme values
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0676 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5837 | она же до штрафа за оборот |
| `rank_ic` | +0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6069 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0324 | RankICIR на окне допуска |
| `sharpe_val` | +1.0407 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5619 | Calmar там же |
| `mdd_val` | +0.4022 | максимальная просадка там же |
| `b2_sharpe` | -0.3172 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0977 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0054 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +206.4789 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9956 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9124 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `0e908435`

## Why this mutation
This model blends the GTJA-style price gap mechanics with a liquidity-conditioned VWAP-to-Close ratio to diversify the alpha signal. By incorporating a decay-smoothed overnight gap component and normalizing via cross-sectional ZSCORE, we aim to reduce the high turnover penalty observed in the parent while improving beta-residual alignment.

## Insights used
- strategy_mutation
- mechanism_expansion
- performance_bottleneck
- parameter_optimization

## Concrete changes from the parent
1. **Integrated an intraday liquidity-based signal (Close vs VWAP) to complement price-gap momentum.** — This addresses the performance bottleneck where pure price signals were failing to isolate stock-specific alpha, helping to reduce correlation with broad market beta.
2. **Applied ZSCORE normalization to the cross-sectional factor output.** — This ensures a consistent cross-sectional distribution, improving the factor's stability and RankIC by preventing outliers from dominating the ranking.
3. **Implemented decay-smoothing on the combined signal using DECAYLINEAR.** — This targets the excessive turnover and autocorrelation issues, allowing for a more stable signal that incurs fewer commission costs while maintaining a meaningful horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3f29c42f` | 2 | evolved | +0.0676 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/3f29c42f.py
@@ -1,13 +1,29 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
+from helper import TS_SUM, SHIFT, ZSCORE, DECAYLINEAR
 
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extracting necessary raw data for cross-sectional calculations
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Price Momentum Component: Gap-based logic (GTJA #187 evolution)
+    # Measures if the current day has a stronger upside bias than the previous day
+    gap_signal = (h - o).where(o > SHIFT(o, 1), 0.0)
+    momentum = TS_SUM(gap_signal, 10)
+    
+    # 2. Microstructure Component: VWAP-to-Close ratio
+    # Captures intraday reversal pressure; if close > vwap, it may suggest short-term exhaustion
+    liquidity_signal = (c / vwap) - 1.0
+    
+    # 3. Combine and smooth to control turnover
+    # Combining momentum and liquidity anomalies into a single signal
+    raw_signal = momentum + liquidity_signal
+    smoothed_signal = DECAYLINEAR(raw_signal, 10)
+    
+    # 4. Cross-sectional normalization for rank-based stability
+    # ZSCORE improves the robustness of the ranking against extreme values
+    return ZSCORE(smoothed_signal)
```

