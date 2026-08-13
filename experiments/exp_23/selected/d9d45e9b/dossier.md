# Фактор `d9d45e9b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate relative price pressure: how the close price diverges from the VWAP
    # This captures short-term microstructure inefficiency (price pressure)
    price_pressure = (close / vwap) - 1
    
    # Normalize by turnover to prevent high-liquidity stocks from dominating the signal
    # This mitigates liquidity-driven noise that hurts beta-neutral performance
    normalized_pressure = price_pressure / (turnover + 1e-9)
    
    # Apply DECAYLINEAR smoothing to reduce signal turnover and improve persistence
    # 60-day window aligns with medium-term structural trends
    smoothed = DECAYLINEAR(normalized_pressure, 60)
    
    # Convert to cross-sectional ranks and apply ZSCORE to stabilize output
    # Ensures the factor is comparable across the cross-section
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7583 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8426 | она же до штрафа за оборот |
| `rank_ic` | +0.0090 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4661 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1639 | RankICIR на окне допуска |
| `sharpe_val` | +0.3948 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5772 | Calmar там же |
| `mdd_val` | +0.3696 | максимальная просадка там же |
| `b2_sharpe` | -0.5035 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0807 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0438 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.7133 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9806 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`dab3bc2a`; explore=`57ad5356`; inspirations=`775da7c4`, `08eb050c`

## Why this mutation
I am synthesizing the trend-following logic from Parent 1 with the microstructural insight of comparing close prices to VWAP, as suggested by mechanism_expansion. By incorporating turnover-normalized volume flow and applying DECAYLINEAR, I aim to both preserve the signal's predictive edge and reduce the high signal turnover found in Parent 2.

## Insights used
- mechanism_expansion
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a VWAP-based price pressure indicator: (close / vwap - 1), normalized by turnover ratio.** — This captures intraday price pressure anomalies, reducing reliance on simple price slopes and helping to isolate stock-specific skill from market-wide trends.
2. **Applied DECAYLINEAR smoothing (60-day window) to the composite factor.** — This dampens high-frequency noise and reduces signal turnover, lowering turnover-related penalties while maintaining long-term trend persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d9d45e9b` | 2 | evolved | +0.7583 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dab3bc2a.py
+++ child/d9d45e9b.py
@@ -1,11 +1,25 @@
-"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import DECAYLINEAR, ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(c, 20)+    # Extract necessary components for microstructure and liquidity analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate relative price pressure: how the close price diverges from the VWAP
+    # This captures short-term microstructure inefficiency (price pressure)
+    price_pressure = (close / vwap) - 1
+    
+    # Normalize by turnover to prevent high-liquidity stocks from dominating the signal
+    # This mitigates liquidity-driven noise that hurts beta-neutral performance
+    normalized_pressure = price_pressure / (turnover + 1e-9)
+    
+    # Apply DECAYLINEAR smoothing to reduce signal turnover and improve persistence
+    # 60-day window aligns with medium-term structural trends
+    smoothed = DECAYLINEAR(normalized_pressure, 60)
+    
+    # Convert to cross-sectional ranks and apply ZSCORE to stabilize output
+    # Ensures the factor is comparable across the cross-section
+    return ZSCORE(RANK(smoothed))
```

