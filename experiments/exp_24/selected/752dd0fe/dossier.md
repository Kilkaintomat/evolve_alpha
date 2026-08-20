# Фактор `752dd0fe` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracted price and volume data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate volume-weighted price divergence (Close vs VWAP)
    # This captures short-term price pressure not captured by plain returns
    divergence = (c - v) / v
    
    # Compute rolling volatility of range (Parkinson-like proxy)
    # This scales signal confidence: higher volatility reduces signal weight
    range_vol = TS_MEAN((h - l) / c, 20)
    
    # Compute smoothed divergence to maintain trend but reduce noise
    # Using 20-day mean to align with information horizon
    smoothed_div = TS_MEAN(divergence, 20)
    
    # Normalize by volatility and rank cross-sectionally
    # Inverse volatility weighting penalizes high-variance regimes
    factor = smoothed_div / (range_vol + 1e-9)
    
    # Return the ranked cross-sectional factor
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4064 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5532 | она же до штрафа за оборот |
| `rank_ic` | +0.0093 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9068 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1767 | RankICIR на окне допуска |
| `sharpe_val` | +0.2732 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4778 | Calmar там же |
| `mdd_val` | +0.3856 | максимальная просадка там же |
| `b2_sharpe` | +0.7474 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1117 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0405 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.7281 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9513 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9739acdd`; explore=`387ab1af`; inspirations=`f7f7e417`, `07a0c0bb`

## Why this mutation
I have replaced simple price-based momentum with a liquidity-sensitive, volatility-adjusted price-volume divergence mechanism. This addresses high autocorrelation, poor Martin ratio, and style crowding by focusing on VWAP-price interaction and range-based volatility normalization, as per program insights.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- Current signal relies solely on close prices. Incorporate high/low range-based volatility (Parkinson) to scale the signal, dynamically reducing weights for high-volatility, lower-confidence regimes.
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented a volume-weighted price divergence signal (Close vs VWAP) normalized by Parkinson-style volatility (High/Low range).** — This replaces the simple SMA(Return) logic with a signal that captures price impact relative to volume and volatility. It improves signal freshness (lower autocorrelation) and robustness to high-drawdown episodes (volatility scaling).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `752dd0fe` | 2 | evolved | +1.4064 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9739acdd.py
+++ child/752dd0fe.py
@@ -1,12 +1,29 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import RANK, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extracted price and volume data
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # Calculate volume-weighted price divergence (Close vs VWAP)
+    # This captures short-term price pressure not captured by plain returns
+    divergence = (c - v) / v
+    
+    # Compute rolling volatility of range (Parkinson-like proxy)
+    # This scales signal confidence: higher volatility reduces signal weight
+    range_vol = TS_MEAN((h - l) / c, 20)
+    
+    # Compute smoothed divergence to maintain trend but reduce noise
+    # Using 20-day mean to align with information horizon
+    smoothed_div = TS_MEAN(divergence, 20)
+    
+    # Normalize by volatility and rank cross-sectionally
+    # Inverse volatility weighting penalizes high-variance regimes
+    factor = smoothed_div / (range_vol + 1e-9)
+    
+    # Return the ranked cross-sectional factor
+    return RANK(factor)
```

