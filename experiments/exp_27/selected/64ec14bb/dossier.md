# Фактор `64ec14bb` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price/volume components for microstructure analysis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate price deviation from VWAP (execution pressure proxy)
    # Use decay to ensure the signal is not just daily noise
    price_pressure = DECAYLINEAR(c / vw - 1, 20)
    
    # Calculate range-based volatility (Parkinson-like proxy)
    # High range relative to mean price often signals high microstructure friction
    vol_range = DECAYLINEAR((h - l) / c, 20)
    
    # Combine into a single alpha factor, Z-scoring for cross-sectional stability
    # We prefer stocks with anomalous relative pressure against volume-weighted average price
    # and filter for volatility regimes to avoid erratic churn
    signal = ZSCORE(price_pressure) - 0.5 * ZSCORE(vol_range)
    
    return signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.7049 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.5446 | она же до штрафа за оборот |
| `rank_ic` | +0.0114 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0044 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2735 | RankICIR на окне допуска |
| `sharpe_val` | +0.7891 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9447 | Calmar там же |
| `mdd_val` | +0.3221 | максимальная просадка там же |
| `b2_sharpe` | +1.6271 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3038 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0890 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.1304 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9438 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a984a448`; explore=`d199cb3a`; inspirations=`0a3de27e`, `75aa5809`

## Why this mutation
This model shifts from brittle, high-turnover price-volume thresholds to a robust microstructure-inspired mechanism using price-to-VWAP deviation and range-based volatility. By leveraging DECAYLINEAR to stabilize signals and ZSCORE for cross-sectional differentiation, it addresses the identified issues of high churn and low predictive persistence.

## Insights used
- [mechanism_design][beneficial][high]
- [turnover_optimization][fragile][medium]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Replaced binary volatility/price thresholds with Z-scored continuous price-to-VWAP deviation and range-volatility ratios.** — Binary thresholds create brittle signals and erratic ranking; continuous Z-scored metrics allow for better discrimination across the cross-section and improve the correlation with forward returns.
2. **Integrated DECAYLINEAR smoothing for structural features.** — High-frequency noise in raw price/volume aggregates causes excessive turnover; applying DECAYLINEAR stabilizes the signal horizon, reducing turnover costs and improving the persistence of the alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `64ec14bb` | 2 | evolved | -3.7049 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a984a448.py
+++ child/64ec14bb.py
@@ -1,13 +1,25 @@
-"""GTJA #84: Guotai-Junan Alpha191 factor. Data: c v pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+from helper import ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    pc = c.shift(1)
-    return TS_SUM(v.where(c > pc, (-v).where(c < pc, 0.0)), 20)+    # Extract basic price/volume components for microstructure analysis
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    
+    # Calculate price deviation from VWAP (execution pressure proxy)
+    # Use decay to ensure the signal is not just daily noise
+    price_pressure = DECAYLINEAR(c / vw - 1, 20)
+    
+    # Calculate range-based volatility (Parkinson-like proxy)
+    # High range relative to mean price often signals high microstructure friction
+    vol_range = DECAYLINEAR((h - l) / c, 20)
+    
+    # Combine into a single alpha factor, Z-scoring for cross-sectional stability
+    # We prefer stocks with anomalous relative pressure against volume-weighted average price
+    # and filter for volatility regimes to avoid erratic churn
+    signal = ZSCORE(price_pressure) - 0.5 * ZSCORE(vol_range)
+    
+    return signal
```

