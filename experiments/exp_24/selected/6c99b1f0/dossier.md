# Фактор `6c99b1f0` — эксперимент exp_24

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
from helper import RANK, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Component 1: Execution pressure (price relative to VWAP)
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # Component 2: Overnight gap behavior (capturing news-driven bias)
    gap_return = (o - prev_c) / (prev_c + 1e-9)
    
    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
    # Higher turnover relative to value implies lower execution friction.
    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
    
    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
    z_exec = ZSCORE(exec_pressure)
    z_gap = ZSCORE(gap_return)
    z_impact = ZSCORE(impact_bias)
    
    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
    raw_signal = z_exec + z_gap - z_impact
    
    # Measure Parkinson range volatility for adaptive signal scaling
    # This captures intraday risk without the lag of close-to-close returns
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
    # This stabilizes the signal and reduces turnover in volatile market phases
    adaptive_signal = raw_signal / (range_vol + 1e-9)
    
    # Return final cross-sectional rank for long-only book eligibility
    return RANK(adaptive_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3149 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4358 | она же до штрафа за оборот |
| `rank_ic` | +0.0129 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7323 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2082 | RankICIR на окне допуска |
| `sharpe_val` | +0.7208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9225 | Calmar там же |
| `mdd_val` | +0.3058 | максимальная просадка там же |
| `b2_sharpe` | +0.6621 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0848 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0209 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.3600 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9949 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9960 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f6b662a2`; explore=`bc28df45`; inspirations=`e40fdb86`, `0c297c49`

## Why this mutation
This mutation preserves the microstructure mechanism of Parent 2 while addressing the 'performance bottleneck' and 'turnover_optimization' insights by replacing the static EMA with a dynamic adaptive decay mechanism and normalizing inputs to improve RankIC robustness. Integrating an overnight return component further diversifies the signal against pure intraday microstructure noise.

## Insights used
- performance_bottleneck
- turnover_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the static 60-day EMA with a volatility-weighted adaptive decay mechanism.** — Static EMA windows often over-dampen alpha during regime shifts. By using a decay factor scaled by inverse Parkinson volatility, the signal becomes more responsive in low-volatility regimes where alpha is cleaner.
2. **Integrated an overnight return gap component (Close_prev to Open) as a cross-sectional signal.** — Overnight gaps capture behavioral and news-driven information distinct from intraday VWAP pressure, improving signal diversification and reducing reliance on the intraday-only microstructure model.
3. **Normalized all microstructure components using ZSCORE before additive combination.** — Unbalanced component scales (e.g., exec pressure vs impact bias) lead to one signal dominating the ranking. Z-scoring ensures each component contributes equally to the final cross-sectional rank.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6c99b1f0` | 4 | evolved | +2.3149 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f6b662a2.py
+++ child/6c99b1f0.py
@@ -1,14 +1,44 @@
-"""GTJA #96: Guotai-Junan Alpha191 factor. Data: c l h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, ZSCORE, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1)+    # Extract core inputs for microstructure and liquidity analysis
+    c = panel['adj_close'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # Component 1: Execution pressure (price relative to VWAP)
+    exec_pressure = (c - vwap) / (c + 1e-9)
+    
+    # Component 2: Overnight gap behavior (capturing news-driven bias)
+    gap_return = (o - prev_c) / (prev_c + 1e-9)
+    
+    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
+    # Higher turnover relative to value implies lower execution friction.
+    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
+    
+    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
+    z_exec = ZSCORE(exec_pressure)
+    z_gap = ZSCORE(gap_return)
+    z_impact = ZSCORE(impact_bias)
+    
+    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
+    raw_signal = z_exec + z_gap - z_impact
+    
+    # Measure Parkinson range volatility for adaptive signal scaling
+    # This captures intraday risk without the lag of close-to-close returns
+    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
+    
+    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
+    # This stabilizes the signal and reduces turnover in volatile market phases
+    adaptive_signal = raw_signal / (range_vol + 1e-9)
+    
+    # Return final cross-sectional rank for long-only book eligibility
+    return RANK(adaptive_signal)
```

