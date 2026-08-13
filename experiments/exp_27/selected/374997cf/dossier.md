# Фактор `374997cf` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, TS_STD, ZSCORE
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume components for microstructure signal
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price anomaly: relative difference between close and VWAP
    # This captures liquidity pressure as price deviates from the volume-weighted average
    price_vwap_diff = (close - vwap) / (vwap + 1e-9)
    
    # Smooth the divergence using a 10-day SMA to reduce noise
    signal = SMA_CN(price_vwap_diff, 10, 2)
    
    # Normalize by trailing volatility to stabilize dispersion across the cross-section
    # This helps mitigate the impact of regimes with different volatility profiles
    vol = TS_STD(close.pct_change(fill_method=None), 20)
    z_signal = signal / (vol + 1e-9)
    
    # Final return of rank-transformed volatility-scaled signal to ensure a robust cross-sectional distribution
    return ZSCORE(z_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2452 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9588 | она же до штрафа за оборот |
| `rank_ic` | -0.0008 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1958 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1797 | RankICIR на окне допуска |
| `sharpe_val` | +0.9708 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1591 | Calmar там же |
| `mdd_val` | +0.3181 | максимальная просадка там же |
| `b2_sharpe` | +1.2208 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1855 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0372 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +114.5625 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8041 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`4a0a303e`; explore=`372753ca`; inspirations=`afa901a8`, `a3c97a5c`

## Why this mutation
The original GTJA #122 suffered from excessive autocorrelation and style crowding by relying on triple-smoothed log-prices. I introduced a volume-weighted VWAP-price divergence mechanism to exploit microstructure frictions while incorporating volatility-scaling to address the drawdowns noted in the parent evaluation.

## Insights used
- Factor uses triple-smoothed log-price return, showing excessive autocorrelation (0.987). This leads to high turnover regularization and low sensitivity. Shift to higher-frequency price dynamics or volume-based signals to improve signal decay.
- The factor relies solely on close price. Incorporate 'value' (ruble turnover) or 'turnover' (ratio) to weight the price momentum, focusing on volume-confirmed moves which are more persistent in beta-neutral books.
- The factor is prone to deep drawdowns; introduce volatility-scaling (e.g., divide by TS_STD) to stabilize performance.

## Concrete changes from the parent
1. **Implemented a volume-weighted VWAP-price divergence metric instead of triple-smoothed log-prices.** — Moving from price momentum to volume-price interaction reduces correlation with canonical momentum styles while targeting microstructure-based liquidity anomalies.
2. **Integrated volatility-scaling using TS_STD to normalize the signal cross-sectionally.** — Scaling by volatility addresses the poor Martin recency metrics of the parents by dampening the impact of high-volatility, low-quality moves.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `374997cf` | 2 | evolved | -3.2452 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4a0a303e` | 1 | seed | -3.1191 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4a0a303e.py
+++ child/374997cf.py
@@ -1,12 +1,25 @@
-"""GTJA #122: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT, LOG
+from helper import SHIFT, RANK, TS_STD, ZSCORE
 from seed_pools.ops import SMA_CN
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2) - SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1)) / SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1)+    # Extracting necessary price and volume components for microstructure signal
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # Calculate volume-weighted price anomaly: relative difference between close and VWAP
+    # This captures liquidity pressure as price deviates from the volume-weighted average
+    price_vwap_diff = (close - vwap) / (vwap + 1e-9)
+    
+    # Smooth the divergence using a 10-day SMA to reduce noise
+    signal = SMA_CN(price_vwap_diff, 10, 2)
+    
+    # Normalize by trailing volatility to stabilize dispersion across the cross-section
+    # This helps mitigate the impact of regimes with different volatility profiles
+    vol = TS_STD(close.pct_change(fill_method=None), 20)
+    z_signal = signal / (vol + 1e-9)
+    
+    # Final return of rank-transformed volatility-scaled signal to ensure a robust cross-sectional distribution
+    return ZSCORE(z_signal)
```

