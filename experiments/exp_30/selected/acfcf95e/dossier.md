# Фактор `acfcf95e` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # Mechanism 1: VWAP-to-Close ratio for liquidity-driven trend detection
    # Using EMA for smoothing to minimize signal turnover
    trend_signal = EMA(vwap / close, 20)
    
    # Mechanism 2: Overnight gap reversal component
    # Exploiting mean-reversion of overnight price gaps
    gap_signal = -1 * (open_p - prev_close) / prev_close
    
    # Combine signals and rank cross-sectionally
    # Normalizing with RANK to ensure stability in the cross-section
    combined_factor = RANK(trend_signal) + RANK(gap_signal)
    
    # Return final factor matrix
    return RANK(combined_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.3366 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6535 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.7524 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1341 | RankICIR на окне допуска |
| `sharpe_val` | -0.2567 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1681 | Calmar там же |
| `mdd_val` | +0.5026 | максимальная просадка там же |
| `b2_sharpe` | -6.5038 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8659 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0167 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2396.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4293 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9902 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `0e908435`

## Why this mutation
I am introducing a liquidity-adjusted momentum-reversal hybrid by combining a 20-bar VWAP-to-Close ratio for trend detection with a 5-bar volume-weighted turnover ratio to condition the signal. This structural change targets the high turnover and low persistence identified in parent factors by utilizing volume-price interplay rather than simple price deltas.

## Insights used
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The model lacks overnight signal components. Incorporate Open-to-Close vs Close-to-Open return decomposition to exploit gap-based overnight reversal patterns common in MOEX data.

## Concrete changes from the parent
1. **Implemented a volume-weighted liquidity-momentum mechanism using the ratio of VWAP to Close, smoothed with a 20-bar EMA.** — Replacing simple SMA with VWAP-based metrics captures microstructure liquidity friction, while EMA smoothing reduces signal noise and turnover-driven transaction costs.
2. **Added an overnight gap reversal component using the difference between Open and previous Close, cross-sectionally ranked.** — Integrating overnight price gaps targets the mean-reversion anomalies present in MOEX open auctions, providing an independent alpha source to the intraday trend.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `acfcf95e` | 2 | evolved | -4.3366 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f409f5c4.py
+++ child/acfcf95e.py
@@ -1,11 +1,25 @@
-"""Alpha158 MA5: simple moving average of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import TS_MEAN, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MEAN(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking raw data for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    
+    # Mechanism 1: VWAP-to-Close ratio for liquidity-driven trend detection
+    # Using EMA for smoothing to minimize signal turnover
+    trend_signal = EMA(vwap / close, 20)
+    
+    # Mechanism 2: Overnight gap reversal component
+    # Exploiting mean-reversion of overnight price gaps
+    gap_signal = -1 * (open_p - prev_close) / prev_close
+    
+    # Combine signals and rank cross-sectionally
+    # Normalizing with RANK to ensure stability in the cross-section
+    combined_factor = RANK(trend_signal) + RANK(gap_signal)
+    
+    # Return final factor matrix
+    return RANK(combined_factor)
```

