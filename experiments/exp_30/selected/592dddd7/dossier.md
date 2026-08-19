# Фактор `592dddd7` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    
    # VWAP deviation anomaly: captures relative buying/selling pressure (microstructure signal)
    # Normalized by the 10-bar mean to ensure stationarity and reduce turnover
    vwap_dev = (close - vwap) / TS_MEAN(vwap, 10)
    
    # Momentum factor: 10-day price momentum scaled by trailing volatility to manage risk and turnover
    # This captures the persistence of returns without the path-dependency noise of cumulative sums
    momentum = (adj_close - TS_MEAN(adj_close, 10)) / TS_STD(adj_close, 10)
    
    # Combine microstructure pressure and momentum into a single cross-sectional signal
    # We use a simple additive combination to balance the two distinct anomalies
    factor = vwap_dev + 0.5 * momentum
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.6755 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9877 | она же до штрафа за оборот |
| `rank_ic` | -0.0099 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.0916 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0056 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0574 | RankICIR на окне допуска |
| `sharpe_val` | +1.6240 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9788 | Calmar там же |
| `mdd_val` | +0.4244 | максимальная просадка там же |
| `b2_sharpe` | -6.1459 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8042 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0080 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1475.1 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7336 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`769bd7b3`; explore=`82579af3`; inspirations=`f409f5c4`, `cee72b8c`

## Why this mutation
This model integrates volume-price microstructure (VWAP deviation) with short-term return persistence, replacing the previous high-turnover cumulative price logic. By combining a normalized VWAP-Close anomaly with a 10-bar volatility-scaled momentum, we aim to reduce signal turnover while capturing stock-specific alpha.

## Insights used
- The current factor uses cumsum of demeaned prices which introduces extreme path dependency and noise, resulting in poor RankIC (-0.0006). Replace this cumulative logic with short-term price-volume interplay mechanisms.
- The factor has an extremely high signal turnover (342.5) and factor_autocorr_raw (0.991), indicating excessive churn. Shift towards slower, more persistent signals to reduce the turnover regularizer and stabilize the IC.
- The current mechanism is a price-only derivative. Introduce volume-price interaction, such as VWAP-deviation or Amihud liquidity proxies, to better capture market microstructure anomalies that persist longer than pure price momentum.

## Concrete changes from the parent
1. **Replaced cumulative price-demeaning logic with a volume-weighted average price (VWAP) deviation anomaly.** — Cumulative price demeaning creates extreme path dependency and noise. VWAP deviation provides a more direct measure of microstructure pressure and relative value, which is a more robust source of alpha than long-term cumulative price history.
2. **Introduced volatility-scaled momentum using a 10-bar window.** — By scaling the price momentum by TS_STD, we neutralize the influence of high-volatility assets, ensuring the factor ranks stocks based on relative performance rather than simple volatility, improving RankIC stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `592dddd7` | 2 | evolved | -4.6755 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/769bd7b3.py
+++ child/592dddd7.py
@@ -1,11 +1,23 @@
-"""GTJA #165: Guotai-Junan Alpha191 factor. GTJA #165 SUMAC realised as a causal cumulative sum; the report leaves the MAX/MIN window implicit, taken as 48. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN
-
+from helper import TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (TS_MAX((c - TS_MEAN(c, 48)).cumsum(), 48) - TS_MIN((c - TS_MEAN(c, 48)).cumsum(), 48)) / TS_STD(c, 48)+    # Extracting necessary price and volume components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    adj_close = panel['adj_close'].unstack('secid')
+    
+    # VWAP deviation anomaly: captures relative buying/selling pressure (microstructure signal)
+    # Normalized by the 10-bar mean to ensure stationarity and reduce turnover
+    vwap_dev = (close - vwap) / TS_MEAN(vwap, 10)
+    
+    # Momentum factor: 10-day price momentum scaled by trailing volatility to manage risk and turnover
+    # This captures the persistence of returns without the path-dependency noise of cumulative sums
+    momentum = (adj_close - TS_MEAN(adj_close, 10)) / TS_STD(adj_close, 10)
+    
+    # Combine microstructure pressure and momentum into a single cross-sectional signal
+    # We use a simple additive combination to balance the two distinct anomalies
+    factor = vwap_dev + 0.5 * momentum
+    
+    return factor
```

