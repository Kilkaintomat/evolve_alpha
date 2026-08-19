# Фактор `ca5f5bbc` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract volume to identify liquidity-driven momentum shifts
    v = panel['volume'].unstack('secid')
    # Extract open and high to capture price movement dynamics
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    # Calculate price momentum relative to open
    price_mom = (h - o) / o.replace(0, 1)
    # Compute volume differential using decaylinear to prioritize recent activity while smoothing
    vol_diff = DECAYLINEAR(v - SHIFT(v, 1), 10)
    # Combine price momentum with volume differential to capture liquidity-validated price shifts
    raw_factor = price_mom * vol_diff
    # Apply ZSCORE to normalize the signal cross-sectionally for consistent ranking
    return ZSCORE(raw_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.4225 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5864 | она же до штрафа за оборот |
| `rank_ic` | +0.0059 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0536 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0698 | RankICIR на окне допуска |
| `sharpe_val` | +0.8618 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4211 | Calmar там же |
| `mdd_val` | +0.4528 | максимальная просадка там же |
| `b2_sharpe` | -3.8401 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7232 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0019 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2403.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3149 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8358 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`cee72b8c`; inspirations=`f409f5c4`, `2e3ab6af`

## Why this mutation
This hybrid approach combines the price-based momentum logic from Parent 1 with the liquidity-sensitive volume dynamics of Parent 2, while incorporating smoothing to address turnover issues. By utilizing a decay-weighted volume differential and normalizing against price-based volatility, we aim to capture better residual returns while curbing the excessive turnover observed in the parents.

## Insights used
- turnover_reduction
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integrated a decay-weighted volume differential to replace raw mean differences.** — Replacing raw TS_MEAN differences with DECAYLINEAR on volume volume differentials reduces signal noise and excessive turnover, helping to stabilize the factor ranking and lower the turnover regularizer.
2. **Normalized the signal using ZSCORE across the cross-section.** — Replacing absolute scaling factors with ZSCORE ensures the signal is comparable across stocks with different liquidity profiles, which improves cross-sectional rank correlation and mitigates the impact of volatility outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ca5f5bbc` | 2 | evolved | -5.4225 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/ca5f5bbc.py
@@ -1,13 +1,18 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract volume to identify liquidity-driven momentum shifts
+    v = panel['volume'].unstack('secid')
+    # Extract open and high to capture price movement dynamics
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    # Calculate price momentum relative to open
+    price_mom = (h - o) / o.replace(0, 1)
+    # Compute volume differential using decaylinear to prioritize recent activity while smoothing
+    vol_diff = DECAYLINEAR(v - SHIFT(v, 1), 10)
+    # Combine price momentum with volume differential to capture liquidity-validated price shifts
+    raw_factor = price_mom * vol_diff
+    # Apply ZSCORE to normalize the signal cross-sectionally for consistent ranking
+    return ZSCORE(raw_factor)
```

