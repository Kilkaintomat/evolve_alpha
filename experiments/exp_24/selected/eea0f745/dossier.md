# Фактор `eea0f745` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate FX trend component for macro-conditional tilt
    fx_ret = fx.pct_change(1)
    
    # Normalize range using a 20-day window to capture price-range anomalies
    # (c - low) / (high - low) is a classic stochastic oscillator core
    range_osc = (c - TS_MIN(l, 20)) / (TS_MAX(h, 20) - TS_MIN(l, 20) + 1e-9)
    
    # Apply macro-beta residualization to isolate stock-specific price pressure
    # This forces the factor to look for residuals rather than macro proxy moves
    macro_beta = REGBETA(range_osc, fx_ret, 60)
    resid = range_osc - macro_beta.shift(1) * fx_ret
    
    # Apply cross-sectional ZSCORE to normalize the distribution per bar
    # This prevents extreme volatility in one stock from dominating the ranking
    return ZSCORE(resid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9529 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2228 | она же до штрафа за оборот |
| `rank_ic` | +0.0114 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9980 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3255 | RankICIR на окне допуска |
| `sharpe_val` | +1.3591 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6212 | Calmar там же |
| `mdd_val` | +0.2873 | максимальная просадка там же |
| `b2_sharpe` | +3.2824 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5434 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0749 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +107.9762 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8362 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f6b662a2`; explore=`29294563`; inspirations=`e40fdb86`, `5b2c6783`

## Why this mutation
This model blends the robust price-range normalization of Parent 1 with the exogenous macro-sensitivity identified as a key expansion area. By incorporating USDRUB dynamics and using a volatility-normalized range, we address the Martin ratio inconsistency and style correlation issues noted in the insights.

## Insights used
- [niche_diversification][beneficial][high]
- [mechanism_expansion][neutral][medium]
- [performance_bottleneck][fragile][high]

## Concrete changes from the parent
1. **Integrated macro-conditioned tilt by incorporating USDRUB daily returns into a price-range normalization formula.** — Incorporating exogenous context like USDRUB volatility helps distinguish stock-specific momentum from macro-driven systemic moves, lowering style correlation to pure price-momentum.
2. **Replaced fixed scalars with ZSCORE-based cross-sectional scaling to normalize the impact of different volatility regimes.** — Using ZSCORE instead of hard-coded multipliers improves robustness against shifts in market volatility and ensures the factor behaves consistently across different time periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eea0f745` | 2 | evolved | +1.9529 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f6b662a2.py
+++ child/eea0f745.py
@@ -1,14 +1,26 @@
-"""GTJA #96: Guotai-Junan Alpha191 factor. Data: c l h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-from seed_pools.ops import SMA_CN
-
+from helper import TS_MAX, TS_MIN, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1)+    # Extract core price components
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+    
+    # Calculate FX trend component for macro-conditional tilt
+    fx_ret = fx.pct_change(1)
+    
+    # Normalize range using a 20-day window to capture price-range anomalies
+    # (c - low) / (high - low) is a classic stochastic oscillator core
+    range_osc = (c - TS_MIN(l, 20)) / (TS_MAX(h, 20) - TS_MIN(l, 20) + 1e-9)
+    
+    # Apply macro-beta residualization to isolate stock-specific price pressure
+    # This forces the factor to look for residuals rather than macro proxy moves
+    macro_beta = REGBETA(range_osc, fx_ret, 60)
+    resid = range_osc - macro_beta.shift(1) * fx_ret
+    
+    # Apply cross-sectional ZSCORE to normalize the distribution per bar
+    # This prevents extreme volatility in one stock from dominating the ranking
+    return ZSCORE(resid)
```

