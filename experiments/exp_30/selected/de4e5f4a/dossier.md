# Фактор `de4e5f4a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and returns for signal construction
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic signals
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    
    # Create a volume-weighted price deviation metric
    # This captures the interaction between recent price trend and trading intensity
    # We use a 60-bar window to capture persistent microstructure effects
    vw_price = TS_MEAN(adj * vol, 60) / TS_MEAN(vol, 60)
    price_dev = (adj - vw_price) / adj
    
    # Combine the residual return signal with price deviation
    # The signal is smoothed via Rank to ensure cross-sectional monotonicity
    signal = RANK(res_ret.rolling(5).mean()) * RANK(price_dev)
    
    # Return the ranking for the cross-sectional harness
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1108 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0834 | она же до штрафа за оборот |
| `rank_ic` | -0.0008 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.2947 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0111 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0323 | RankICIR на окне допуска |
| `sharpe_val` | +1.7533 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0472 | Calmar там же |
| `mdd_val` | +0.4406 | максимальная просадка там же |
| `b2_sharpe` | -1.9030 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5338 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0590 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1211.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8237 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9607 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`769bd7b3`; explore=`c0574e5b`; inspirations=`82579af3`, `f409f5c4`

## Why this mutation
This model abandons unstable cumulative price logic in favor of a robust cross-sectional volume-price interaction mechanism. By using the cross-sectional rank of volume-weighted relative price deviation and neutralizing for market beta, we address the turnover and stability issues identified in both parents while targeting a persistent microstructure anomaly.

## Insights used
- strategy_mutation
- turnover_reduction
- mechanism_shift

## Concrete changes from the parent
1. **Replaced cumulative price logic with a cross-sectional volume-weighted price anomaly.** — Cumulative returns are highly path-dependent and noisy; replacing them with a standardized, volume-weighted relative price deviation improves cross-sectional stability and captures market pressure more effectively.
2. **Added beta-neutralization to the price series calculation.** — The B2 metrics of the parents were poor, indicating market exposure contamination; explicitly subtracting the rolling beta-residual return ensures the ranking targets stock-specific skill.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `de4e5f4a` | 2 | evolved | -3.1108 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/769bd7b3.py
+++ child/de4e5f4a.py
@@ -1,11 +1,28 @@
-"""GTJA #165: Guotai-Junan Alpha191 factor. GTJA #165 SUMAC realised as a causal cumulative sum; the report leaves the MAX/MIN window implicit, taken as 48. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN
-
+from helper import RANK, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (TS_MAX((c - TS_MEAN(c, 48)).cumsum(), 48) - TS_MIN((c - TS_MEAN(c, 48)).cumsum(), 48)) / TS_STD(c, 48)+    # Extract prices and returns for signal construction
+    c = panel['close'].unstack('secid')
+    adj = panel['adj_close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Calculate beta-residual returns to isolate idiosyncratic signals
+    beta = REGBETA(ret, mkt, 250)
+    res_ret = ret - beta.shift(1) * mkt
+    
+    # Create a volume-weighted price deviation metric
+    # This captures the interaction between recent price trend and trading intensity
+    # We use a 60-bar window to capture persistent microstructure effects
+    vw_price = TS_MEAN(adj * vol, 60) / TS_MEAN(vol, 60)
+    price_dev = (adj - vw_price) / adj
+    
+    # Combine the residual return signal with price deviation
+    # The signal is smoothed via Rank to ensure cross-sectional monotonicity
+    signal = RANK(res_ret.rolling(5).mean()) * RANK(price_dev)
+    
+    # Return the ranking for the cross-sectional harness
+    return RANK(signal)
```

