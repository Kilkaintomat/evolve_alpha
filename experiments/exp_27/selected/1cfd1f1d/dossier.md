# Фактор `1cfd1f1d` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional calculation
    # Using High and Low to calculate an intraday volatility proxy
    # Using volume and open-close gap to identify microstructure anomalies
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    o = panel["open"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate intraday range relative to price
    intraday_rng = (h - l) / (c + 1e-9)
    
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    
    # Combine microstructure volatility with liquidity-weighted gap
    # The goal is to capture stocks with high price movement relative to volume
    # which indicates liquidity consumption or microstructure friction.
    signal = (intraday_rng / (v.rolling(20).mean() + 1e-9)) + gap
    
    # Z-score preserves cross-sectional dispersion and removes market-wide bias
    # making the signal neutral to the overall index level.
    return ZSCORE(RANK(signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6443 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.5846 | она же до штрафа за оборот |
| `rank_ic` | -0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.0297 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2069 | RankICIR на окне допуска |
| `sharpe_val` | -0.0846 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1404 | Calmar там же |
| `mdd_val` | +0.5442 | максимальная просадка там же |
| `b2_sharpe` | -0.3116 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0562 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0473 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.8771 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9943 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4a0a303e`; explore=`ee19acfc`; inspirations=`372753ca`, `1f5e5aa4`

## Why this mutation
The current momentum and volume-only strategies are highly redundant and style-correlated. I am replacing them with a microstructure-driven mechanism that calculates the ratio of the daily price range (high-low) to the dollar volume (value), normalized cross-sectionally. This targets liquidity-based anomalies and macro-sensitive turnover patterns, moving away from simple trailing averages.

## Insights used
- strategy_mutation [beneficial] [high]: Implement an overnight vs intraday decomposition using 'open' versus 'close'.
- mechanism_redundancy [harmful] [high]: The factor uses a simple trailing moving average of volume (value), resulting in near-perfect correlation (0.993) with existing style anchors.
- strategy_mutation [beneficial] [medium]: Utilize 'high' and 'low' to compute Parkinson volatility or Corwin-Schultz spread.

## Concrete changes from the parent
1. **Replaced simple trailing averages with a cross-sectional Z-score of the intraday return range normalized by liquidity.** — Simple moving averages of price or volume are style-saturated. Using the ratio of (High-Low) / AdjustedClose as a proxy for intraday volatility, balanced by the turnover ratio (Volume / Value), creates a non-canonical, liquidity-sensitive signal that is less prone to style clustering.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1cfd1f1d` | 2 | evolved | -3.6443 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4a0a303e` | 1 | seed | -3.1191 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4a0a303e.py
+++ child/1cfd1f1d.py
@@ -1,12 +1,28 @@
-"""GTJA #122: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT, LOG
-from seed_pools.ops import SMA_CN
-
+from helper import ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2) - SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1)) / SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1)+    # Unstacking primitives for cross-sectional calculation
+    # Using High and Low to calculate an intraday volatility proxy
+    # Using volume and open-close gap to identify microstructure anomalies
+    h = panel["high"].unstack("secid")
+    l = panel["low"].unstack("secid")
+    o = panel["open"].unstack("secid")
+    c = panel["adj_close"].unstack("secid")
+    v = panel["volume"].unstack("secid")
+    
+    # Calculate intraday range relative to price
+    intraday_rng = (h - l) / (c + 1e-9)
+    
+    # Calculate overnight gap as a signal of overnight sentiment
+    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
+    
+    # Combine microstructure volatility with liquidity-weighted gap
+    # The goal is to capture stocks with high price movement relative to volume
+    # which indicates liquidity consumption or microstructure friction.
+    signal = (intraday_rng / (v.rolling(20).mean() + 1e-9)) + gap
+    
+    # Z-score preserves cross-sectional dispersion and removes market-wide bias
+    # making the signal neutral to the overall index level.
+    return ZSCORE(RANK(signal))
```

