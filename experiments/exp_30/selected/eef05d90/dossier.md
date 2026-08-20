# Фактор `eef05d90` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    
    # 1. Overnight gap: measures the price move from close to open
    # Mean reversion logic: overnight overreactions usually revert during the day
    overnight_gap = (o - prev_c) / prev_c
    
    # 2. Intraday price-volume divergence: using open-to-close returns
    # Price moves on low relative volume often signal exhaustion
    intraday_ret = (c - o) / o
    volume_pressure = vol / vol.rolling(60).mean() # Relative volume pressure
    
    # Signal construction: combine gap reversion with intraday divergence
    # Negative sign on gap represents mean reversion expectation
    # Dividing return by volume pressure penalizes impulsive moves on low volume
    raw_alpha = (-1.0 * overnight_gap) + (intraday_ret / (volume_pressure.replace(0, 1e-6)))
    
    # 3. Smoothing and normalization
    # DECAYLINEAR (60) reduces signal noise and turnover to curb the regularizer
    # ZSCORE forces cross-sectional distribution to improve ranking stability
    smoothed = DECAYLINEAR(raw_alpha, 60)
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.1104 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2329 | она же до штрафа за оборот |
| `rank_ic` | +0.0023 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8450 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0722 | RankICIR на окне допуска |
| `sharpe_val` | +1.0302 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5429 | Calmar там же |
| `mdd_val` | +0.4059 | максимальная просадка там же |
| `b2_sharpe` | -0.5850 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2023 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0047 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +537.3393 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9624 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6822 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9cbed0db`; explore=`55bfd973`; inspirations=`88a25a35`, `3d70a220`

## Why this mutation
The previous momentum-based mechanism was highly redundant and suffered from high turnover. By shifting to an intraday price-volume divergence mechanism (intraday return vs volume pressure) and incorporating an overnight gap reversal, this design directly targets the microstructure inefficiencies identified in the insights, bypassing stale momentum signals.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [turnover_reduction][rigid][high]

## Concrete changes from the parent
1. **Replaced slow momentum with intraday volume-price divergence.** — Intraday divergence between price change and volume pressure captures microstructure inefficiency faster than long-window momentum, reducing reliance on stale signals.
2. **Added an overnight gap reversal component.** — Overnight gaps often overreact; incorporating this as a mean-reversion signal improves the alpha's responsiveness to market open dynamics.
3. **Increased smoothing window and applied cross-sectional normalization.** — Larger smoothing windows and ZSCORE normalization reduce signal churn and ensure the factor remains robust across the 50-name liquid universe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eef05d90` | 2 | evolved | -1.1104 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9cbed0db.py
+++ child/eef05d90.py
@@ -1,12 +1,30 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import ZSCORE, SHIFT, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Unstacking metrics to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Overnight gap: measures the price move from close to open
+    # Mean reversion logic: overnight overreactions usually revert during the day
+    overnight_gap = (o - prev_c) / prev_c
+    
+    # 2. Intraday price-volume divergence: using open-to-close returns
+    # Price moves on low relative volume often signal exhaustion
+    intraday_ret = (c - o) / o
+    volume_pressure = vol / vol.rolling(60).mean() # Relative volume pressure
+    
+    # Signal construction: combine gap reversion with intraday divergence
+    # Negative sign on gap represents mean reversion expectation
+    # Dividing return by volume pressure penalizes impulsive moves on low volume
+    raw_alpha = (-1.0 * overnight_gap) + (intraday_ret / (volume_pressure.replace(0, 1e-6)))
+    
+    # 3. Smoothing and normalization
+    # DECAYLINEAR (60) reduces signal noise and turnover to curb the regularizer
+    # ZSCORE forces cross-sectional distribution to improve ranking stability
+    smoothed = DECAYLINEAR(raw_alpha, 60)
+    return ZSCORE(smoothed)
```

