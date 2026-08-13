# Фактор `2758aa46` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, TS_STD, DECAYLINEAR
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data aligned by (begin, secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Sector-neutralized price momentum component
    # Using a 0.6/0.4 blend as a structural anchor
    mix = c * 0.6 + o * 0.4
    neut = INDNEUTRALIZE(mix, sec)
    # Increase window to 22 for monthly trend capture
    t1 = RANK(DELTA(neut, 22))

    # Volume-price interaction component
    # Using 22-day window to reduce noise and churn
    adv = TS_MEAN(val, 22)
    t2 = RANK(TS_CORR(TS_RANK(vw, 22), TS_RANK(adv, 22), 22))

    # Use continuous difference instead of boolean thresholding to improve RankIC stability
    raw_signal = t1 - t2

    # Normalize by volatility to improve risk-adjusted execution consistency
    # Dividing by 22-day trailing std of returns
    vol_scale = TS_STD(ret, 22).replace(0.0, np.nan)
    final_signal = raw_signal / vol_scale

    # Apply DECAYLINEAR to further smooth the signal and reduce daily turnover churn
    return DECAYLINEAR(final_signal, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5771 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6838 | она же до штрафа за оборот |
| `rank_ic` | +0.0068 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7512 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1261 | RankICIR на окне допуска |
| `sharpe_val` | +1.0333 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1219 | Calmar там же |
| `mdd_val` | +0.3268 | максимальная просадка там же |
| `b2_sharpe` | +1.3357 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1678 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0424 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.6631 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9703 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9885 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a8c7b0de`; explore=`8d49ab97`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This mutation preserves the structurally sound sector-neutralized price momentum mechanism from the rare Parent 2, while addressing the excessive turnover and inconsistent performance noted in the insights. By replacing the brittle boolean rank-comparison with a continuous difference and introducing a volatility-scaling term and longer-window smoothing, we expect to stabilize the signal and improve its long-term ranking quality.

## Insights used
- The factor relies on raw return sums. The high turnover (122.6) and low ic_decay_horizon (2.9) suggest this is purely short-term noise. Replace return sums with liquidity-adjusted volume-price interaction dynamics.
- Current signal turnover is 154.4, resulting in a heavy 0.386 regularizer penalty. The factor is too volatile (autocorr 0.420). Increase smoothing window in TS_CORR or use DECAYLINEAR to lower churn.
- Changing to a continuous difference (t1 - t2) often improves RankIC stability and reduces noise in ranking orders.
- The martin_recency (-0.999) indicates poor consistency in profit delivery. Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the signal and improve the risk-adjusted execution.

## Concrete changes from the parent
1. **Transitioned from discrete boolean thresholding to a continuous difference based signal.** — Boolean markers in cross-sectional factors lead to abrupt ranking changes, causing high turnover. A continuous difference allows for more nuanced ranking and improves the stability of the IC.
2. **Introduced volatility scaling by dividing the core factor by the 22-day rolling standard deviation of returns.** — Volatility-adjusted signals tend to exhibit more consistent performance (improving Martin ratio) by preventing high-volatility, low-quality stocks from dominating the ranking.
3. **Extended the information horizon by shifting time-series operators from 3-day to 22-day windows.** — Shorter windows contribute to noise and high turnover. A 22-day window aligns better with the MOEX liquidity and the T+2 execution lag, capturing more persistent trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2758aa46` | 2 | evolved | +0.5771 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a8c7b0de.py
+++ child/2758aa46.py
@@ -1,13 +1,40 @@
-"""GTJA #37: Guotai-Junan Alpha191 factor. Data: o ret."""
 from __future__ import annotations
 
 import pandas as pd
+import numpy as np
 
-from helper import RANK, TS_SUM, SHIFT
+from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, TS_STD, DECAYLINEAR
+from seed_pools.ops import INDNEUTRALIZE
 
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return -1 * RANK(TS_SUM(o, 5) * TS_SUM(ret, 5) - SHIFT(TS_SUM(o, 5) * TS_SUM(ret, 5), 10))+    # Extract input data aligned by (begin, secid)
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    sec = panel['sector'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Sector-neutralized price momentum component
+    # Using a 0.6/0.4 blend as a structural anchor
+    mix = c * 0.6 + o * 0.4
+    neut = INDNEUTRALIZE(mix, sec)
+    # Increase window to 22 for monthly trend capture
+    t1 = RANK(DELTA(neut, 22))
+
+    # Volume-price interaction component
+    # Using 22-day window to reduce noise and churn
+    adv = TS_MEAN(val, 22)
+    t2 = RANK(TS_CORR(TS_RANK(vw, 22), TS_RANK(adv, 22), 22))
+
+    # Use continuous difference instead of boolean thresholding to improve RankIC stability
+    raw_signal = t1 - t2
+
+    # Normalize by volatility to improve risk-adjusted execution consistency
+    # Dividing by 22-day trailing std of returns
+    vol_scale = TS_STD(ret, 22).replace(0.0, np.nan)
+    final_signal = raw_signal / vol_scale
+
+    # Apply DECAYLINEAR to further smooth the signal and reduce daily turnover churn
+    return DECAYLINEAR(final_signal, 5)
```

