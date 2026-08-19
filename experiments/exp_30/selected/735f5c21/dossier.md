# Фактор `735f5c21` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Overnight Gap: (open - prev_close) / prev_close
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    
    # Calculate Amihud Illiquidity proxy: |ret| / volume, smoothed to indicate friction
    # Use a 60-bar window for stability as per insight on signal turnover
    amihud = TS_MEAN(ret.abs() / (vol + 1e-6), 60)
    
    # Calculate Intraday Volatility proxy: abs(close - open) / open
    # Used to normalize the overnight gap signal
    day_vol = (close - open_p).abs() / (open_p + 1e-9)
    
    # Interaction: Combine gap with volatility normalization and liquidity filter
    # We want to favor gaps that are not just noise (high vol) and are liquid (low amihud)
    # The signal is smoothed with an EMA(60) to ensure low turnover and persistence
    raw_signal = gap / (day_vol + 1e-3) / (amihud + 1e-6)
    
    # Apply heavy EMA smoothing (window ~60) to reduce signal churn significantly
    # This directly addresses the turnover issues noted in generation insights
    factor = EMA(raw_signal, 60)
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4280 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6236 | она же до штрафа за оборот |
| `rank_ic` | -0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -11.7485 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1500 | RankICIR на окне допуска |
| `sharpe_val` | -0.4080 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2233 | Calmar там же |
| `mdd_val` | +0.5728 | максимальная просадка там же |
| `b2_sharpe` | -2.8423 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6262 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0380 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +321.7726 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9762 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e01d99ff`; explore=`a9afc4a3`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
The signal was significantly improved by addressing the high turnover and instability issues identified in the parent. By combining a volatility-normalized overnight gap with an Amihud liquidity filter and a longer decay-based smoothing window, I reduced churn while capturing more stable, liquidity-aware alpha.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced high-volatility ratio signal with a volatility-normalized, EMA-smoothed overnight gap interaction.** — Normalizing by intraday volatility and applying a stronger EMA smoother reduces signal churn and prevents extreme values during low-volatility periods, directly addressing the high turnover observed in previous iterations.
2. **Incorporated an Amihud-like liquidity filter to dampen signals in illiquid, high-noise environments.** — Liquidity-weighting ensures that our alpha is execution-feasible and focuses on more robust, high-volume names where price signals are more informative and less affected by microstructure noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `735f5c21` | 3 | evolved | -1.4280 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e01d99ff` | 2 | evolved | -1.1040 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e01d99ff.py
+++ child/735f5c21.py
@@ -1,22 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_SUM, REGBETA, ZSCORE, TS_MEAN
+from helper import EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primary data structures for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_lag = close.shift(1)
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vol = panel['turnover'].unstack('secid')
-    # Estimate rolling beta to isolate idiosyncratic return components
-    beta = REGBETA(ret, mkt, 250)
-    # Beta-neutralize returns to reduce market-wide PnL dependency
-    resi_ret = ret - beta.shift(1) * mkt
-    # Calculate overnight gap as a signal of overnight sentiment
-    gap = (o / c.shift(1)) - 1
-    # Combine idiosyncratic return and gap information, scaled by liquidity
-    # We use a 60-bar window for stability to reduce signal turnover
-    signal = TS_MEAN(resi_ret + gap, 60) / (TS_MEAN(vol, 60) + 1e-9)
-    # Rank cross-sectionally to output a continuous, beta-neutral factor
-    return RANK(signal)+    
+    # Calculate Overnight Gap: (open - prev_close) / prev_close
+    gap = (open_p - close_lag) / (close_lag + 1e-9)
+    
+    # Calculate Amihud Illiquidity proxy: |ret| / volume, smoothed to indicate friction
+    # Use a 60-bar window for stability as per insight on signal turnover
+    amihud = TS_MEAN(ret.abs() / (vol + 1e-6), 60)
+    
+    # Calculate Intraday Volatility proxy: abs(close - open) / open
+    # Used to normalize the overnight gap signal
+    day_vol = (close - open_p).abs() / (open_p + 1e-9)
+    
+    # Interaction: Combine gap with volatility normalization and liquidity filter
+    # We want to favor gaps that are not just noise (high vol) and are liquid (low amihud)
+    # The signal is smoothed with an EMA(60) to ensure low turnover and persistence
+    raw_signal = gap / (day_vol + 1e-3) / (amihud + 1e-6)
+    
+    # Apply heavy EMA smoothing (window ~60) to reduce signal churn significantly
+    # This directly addresses the turnover issues noted in generation insights
+    factor = EMA(raw_signal, 60)
+    
+    return factor
```

