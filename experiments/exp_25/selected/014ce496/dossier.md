# Фактор `014ce496` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Calculate microstructure signals: price change and intraday return
    # Use 20-day trend for consistency with established momentum anomalies
    price_diff = c - SHIFT(c, 20)
    intraday_return = (c - o) / o

    # Combine price-volume interplay using rank-transformed liquidity
    # This dampens the noise of raw turnover while retaining structural information
    liquidity_weight = RANK(v)
    momentum_signal = price_diff * liquidity_weight
    intraday_signal = intraday_return * liquidity_weight

    # Aggregate signals into a composite and apply smoothing to reduce churn
    # DECAYLINEAR acts as a recency-weighted stabilizer for the signal
    raw_signal = momentum_signal + (intraday_signal * 0.5)
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Cross-sectional standardization to stabilize rank distribution
    # ZSCORE forces the signal into a mean-zero, unit-variance space per bar
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6759 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7336 | она же до штрафа за оборот |
| `rank_ic` | +0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4217 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2204 | RankICIR на окне допуска |
| `sharpe_val` | +0.8818 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2383 | Calmar там же |
| `mdd_val` | +0.2688 | максимальная просадка там же |
| `b2_sharpe` | +2.6016 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4389 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0847 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.0675 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9802 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9940 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`73af7c4d`; explore=`79e71138`; inspirations=`deddb5cc`, `29f24b2b`

## Why this mutation
I have combined the liquidity-weighted momentum mechanism with a decay-linear smoothing operator to address the high turnover identified in lineage stats. The transition to a cross-sectional ZSCORE on an exponentially weighted price-volume interaction reduces the signal noise while keeping the microstructure focus.

## Insights used
- turnover_optimization
- mechanism_design
- threshold_tuning

## Concrete changes from the parent
1. **Integrated DECAYLINEAR smoothing on the final composite signal to dampen high-frequency fluctuations.** — High signal turnover (118.9) was a primary fitness drain; smoothing the signal over a 20-bar horizon reduces rank churn and transaction costs without sacrificing the underlying microstructure anomaly.
2. **Replaced simple volume product with a liquidity-adjusted price change using RANK(turnover) to normalize cross-sectional differences.** — Ranking turnover instead of using raw volume levels makes the mechanism more robust to variations in average daily volume across the cross-section, which helps generalize the anomaly.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `014ce496` | 3 | evolved | +1.6759 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `73af7c4d` | 1 | seed | -1.2098 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73af7c4d.py
+++ child/014ce496.py
@@ -1,17 +1,30 @@
-"""GTJA #55: Guotai-Junan Alpha191 factor. Data: c o h l pc."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    pc = c.shift(1)
-    return TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 20)+    # Extract basic inputs
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+
+    # Calculate microstructure signals: price change and intraday return
+    # Use 20-day trend for consistency with established momentum anomalies
+    price_diff = c - SHIFT(c, 20)
+    intraday_return = (c - o) / o
+
+    # Combine price-volume interplay using rank-transformed liquidity
+    # This dampens the noise of raw turnover while retaining structural information
+    liquidity_weight = RANK(v)
+    momentum_signal = price_diff * liquidity_weight
+    intraday_signal = intraday_return * liquidity_weight
+
+    # Aggregate signals into a composite and apply smoothing to reduce churn
+    # DECAYLINEAR acts as a recency-weighted stabilizer for the signal
+    raw_signal = momentum_signal + (intraday_signal * 0.5)
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+
+    # Cross-sectional standardization to stabilize rank distribution
+    # ZSCORE forces the signal into a mean-zero, unit-variance space per bar
+    return ZSCORE(smoothed_signal)
```

