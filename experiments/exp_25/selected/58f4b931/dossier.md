# Фактор `58f4b931` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Liquidity pressure: (Price - VWAP) / Price captures intraday mean-reversion
    # Positive values imply price is extended from the average execution price
    liquidity_pressure = (close - vwap) / close
    
    # 21-day Reversal: Capture mean reversion over a stable window
    # Longer window (21 vs 5 days) reduces noise and turnover
    reversal = -1.0 * (close / SHIFT(close, 21) - 1.0)
    
    # Price-volume interaction to filter out low-conviction movements
    # Signals that coincide with price trends are generally more robust
    vol_price_trend = TS_CORR(close, panel['volume'].unstack('secid'), 20)
    
    # Composite signal: Combine pressure, reversal, and trend-correlation
    # We rank components individually to make them scale-invariant before combination
    raw_signal = RANK(liquidity_pressure) + RANK(reversal) + RANK(vol_price_trend)
    
    # Final smoothing: DECAYLINEAR over 60 bars to reduce churn
    # This is critical to lower the turnover regularizer and stabilize the Martin ratio
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.5933 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.5422 | она же до штрафа за оборот |
| `rank_ic` | -0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0761 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1568 | RankICIR на окне допуска |
| `sharpe_val` | -0.1811 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1500 | Calmar там же |
| `mdd_val` | +0.4605 | максимальная просадка там же |
| `b2_sharpe` | -1.8675 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2454 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0329 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.4461 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9944 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9801 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c2984d`; explore=`1d5052f5`; inspirations=`6788978b`, `775c3483`

## Why this mutation
I am replacing the high-turnover EMA-based momentum with a lower-frequency microstructure alpha factor. By combining a 21-day reversal with a trend-relative liquidity pressure metric and smoothing it via a long-horizon DECAYLINEAR, I address both the signal turnover issue and the need for structural (non-momentum) alpha.

## Insights used
- [mechanism_redundancy][harmful][high]
- [turnover_optimization][rigid][medium]
- [feature_engineering][beneficial][high]

## Concrete changes from the parent
1. **Replaced the fragile short-term momentum EMA(10) with a 60-bar DECAYLINEAR smoothing for lower churn.** — High turnover (55.4) was a primary fitness drain; linear decay over a longer horizon provides stable weightings that reduce unnecessary trading while maintaining signal persistence.
2. **Introduced a 21-day reversal mechanism and liquidity pressure differential as the core alpha driver.** — Standard momentum is crowded (style_max_corr=0.4-0.7); shifting toward a 21-day mean-reversion filter based on price-VWAP deviations captures microstructure inefficiencies that are structurally distinct from momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `58f4b931` | 5 | evolved | -4.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c3c2984d` | 1 | seed | +1.1130 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c3c2984d.py
+++ child/58f4b931.py
@@ -1,12 +1,31 @@
-"""GTJA #169: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import RANK, SHIFT, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 26), 10, 1)+    # Unstacking data to wide format
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Liquidity pressure: (Price - VWAP) / Price captures intraday mean-reversion
+    # Positive values imply price is extended from the average execution price
+    liquidity_pressure = (close - vwap) / close
+    
+    # 21-day Reversal: Capture mean reversion over a stable window
+    # Longer window (21 vs 5 days) reduces noise and turnover
+    reversal = -1.0 * (close / SHIFT(close, 21) - 1.0)
+    
+    # Price-volume interaction to filter out low-conviction movements
+    # Signals that coincide with price trends are generally more robust
+    vol_price_trend = TS_CORR(close, panel['volume'].unstack('secid'), 20)
+    
+    # Composite signal: Combine pressure, reversal, and trend-correlation
+    # We rank components individually to make them scale-invariant before combination
+    raw_signal = RANK(liquidity_pressure) + RANK(reversal) + RANK(vol_price_trend)
+    
+    # Final smoothing: DECAYLINEAR over 60 bars to reduce churn
+    # This is critical to lower the turnover regularizer and stabilize the Martin ratio
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    return RANK(smoothed_signal)
```

