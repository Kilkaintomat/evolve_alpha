# Фактор `4f57b39d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures to wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta to neutralize market exposure; estimate over 250-bar rolling window
    beta = REGBETA(ret, mkt_ret, 250)
    # Compute beta-residual return to isolate stock-specific skill
    residual_ret = ret - beta * mkt_ret
    
    # Microstructure: Overnight Gap (Open/PrevClose) and Intraday Liquidity pressure (VWAP/Close)
    # Normalizing via ZSCORE ensures cross-sectional robustness and improves RankIC stability
    gap = ZSCORE(o / prev_c - 1)
    liquidity_pressure = ZSCORE(vwap / c - 1)
    
    # Combine signals: Momentum (residual) combined with microstructure mean-reversion signals
    # Using a 50-bar mean to stabilize the long-term trend component while keeping liquidity fast
    signal = TS_MEAN(residual_ret, 50) + 0.5 * gap + 0.5 * liquidity_pressure
    
    # Apply RANK to ensure the final output is a cross-sectional ordering
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -7.8292 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6494 | она же до штрафа за оборот |
| `rank_ic` | -0.0065 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.9080 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0382 | RankICIR на окне допуска |
| `sharpe_val` | +0.3128 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1059 | Calmar там же |
| `mdd_val` | +0.4407 | максимальная просадка там же |
| `b2_sharpe` | -9.1725 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9343 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0363 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2871.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1146 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9900 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
I synthesized a liquidity-conditioned microstructure mechanism by combining overnight gap dynamics with intraday VWAP-price deviations, replacing pure price volatility with a residualized liquidity factor to reduce style crowding and beta-dependency. This hybrid approach addresses the negative beta-neutral performance of the parent by explicitly removing market exposure via beta-residualization and using continuous ranking metrics instead of binary conditions.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_change [neutral] [high]
- mechanism_expansion [beneficial] [high]

## Concrete changes from the parent
1. **Implemented beta-residualized price momentum by subtracting the rolling beta-weighted market return from individual stock returns.** — This addresses the negative beta-neutral performance observed in the parents, ensuring the factor captures stock-specific alpha rather than broad market beta.
2. **Integrated an overnight gap feature (open vs previous close) and VWAP-close deviation to capture intraday microstructure reversals.** — This diversifies the signal mechanism beyond simple price momentum, helping to lower style correlation and reduce factor churn by focusing on microstructure anomalies.
3. **Replaced binary conditional logic with continuous normalized metrics using ZSCORE for cross-sectional stability.** — Continuous metrics improve the RankIC stability and provide a more informative signal than binary indicators which are susceptible to noise at threshold boundaries.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f57b39d` | 2 | evolved | -7.8292 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/4f57b39d.py
@@ -1,12 +1,29 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, ZSCORE, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Unstack primary data structures to wide formats for cross-sectional calculation
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate beta to neutralize market exposure; estimate over 250-bar rolling window
+    beta = REGBETA(ret, mkt_ret, 250)
+    # Compute beta-residual return to isolate stock-specific skill
+    residual_ret = ret - beta * mkt_ret
+    
+    # Microstructure: Overnight Gap (Open/PrevClose) and Intraday Liquidity pressure (VWAP/Close)
+    # Normalizing via ZSCORE ensures cross-sectional robustness and improves RankIC stability
+    gap = ZSCORE(o / prev_c - 1)
+    liquidity_pressure = ZSCORE(vwap / c - 1)
+    
+    # Combine signals: Momentum (residual) combined with microstructure mean-reversion signals
+    # Using a 50-bar mean to stabilize the long-term trend component while keeping liquidity fast
+    signal = TS_MEAN(residual_ret, 50) + 0.5 * gap + 0.5 * liquidity_pressure
+    
+    # Apply RANK to ensure the final output is a cross-sectional ordering
+    return RANK(signal)
```

