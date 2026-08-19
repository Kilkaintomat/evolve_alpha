# Фактор `8f193f8f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_MEAN, TS_SUM, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and handle missing values for calculation
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Estimate beta using a 250-bar rolling window to ensure market neutrality
    # This addresses the negative beta-neutral book performance observed in parent lineages
    beta = REGBETA(ret, mkt_ret, 250)
    
    # 2. Construct beta-residual return to focus on stock-specific alpha
    # This isolates the idiosyncratic component of returns from market-wide movements
    res_ret = ret - beta * mkt_ret
    
    # 3. Build a liquidity-based anomaly metric (Amihud proxy)
    # Amihud = |res_ret| / volume. High liquidity pressure often predicts mean reversion.
    # Using volume + 1 to avoid division by zero.
    amihud = abs(res_ret) / (v + 1)
    
    # 4. Smooth the liquidity signal to reduce churn (turnover reduction strategy)
    # EMA with span 60 bars (approx. 6 days) balances persistence with reactivity.
    smoothed_factor = EMA(amihud, 60)
    
    # 5. Return cross-sectional rank as the final signal.
    # Ranking ensures the factor is distribution-invariant and fits the long-only book harness.
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0560 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4705 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5034 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0315 | RankICIR на окне допуска |
| `sharpe_val` | +1.2624 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7277 | Calmar там же |
| `mdd_val` | +0.3696 | максимальная просадка там же |
| `b2_sharpe` | +1.0263 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2754 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0272 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +165.8199 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`769bd7b3`; explore=`c0574e5b`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
The new mechanism shifts from high-churn cumulative price transforms to a robust, beta-neutralized liquidity anomaly using Amihud-like price-volume interaction. By incorporating market-residualization and smoothing via EMA, the factor is designed to capture persistent microstructure signals while minimizing the turnover penalty observed in parent factors.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Implemented beta-neutralized return calculation and replaced cumulative price logic with a persistent Amihud-style price-volume impact metric.** — Cumulative price series often suffer from path dependency and high turnover. Using the ratio of absolute returns to volume (Amihud) provides a structural measure of liquidity pressure that is more persistent and less prone to short-term churn.
2. **Added exponential smoothing (EMA) to the factor output to lower signal volatility and reduce turnover regularizer penalty.** — High turnover (300+) was a primary driver of negative fitness in both parents. Applying EMA(span=60) forces the ranking to evolve gradually rather than jumping, which stabilizes the IC and reduces execution costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8f193f8f` | 2 | evolved | +0.0560 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/769bd7b3.py
+++ child/8f193f8f.py
@@ -1,11 +1,31 @@
-"""GTJA #165: Guotai-Junan Alpha191 factor. GTJA #165 SUMAC realised as a causal cumulative sum; the report leaves the MAX/MIN window implicit, taken as 48. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN
-
+from helper import REGBETA, EMA, TS_MEAN, TS_SUM, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (TS_MAX((c - TS_MEAN(c, 48)).cumsum(), 48) - TS_MIN((c - TS_MEAN(c, 48)).cumsum(), 48)) / TS_STD(c, 48)+    # Unstack data and handle missing values for calculation
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Estimate beta using a 250-bar rolling window to ensure market neutrality
+    # This addresses the negative beta-neutral book performance observed in parent lineages
+    beta = REGBETA(ret, mkt_ret, 250)
+    
+    # 2. Construct beta-residual return to focus on stock-specific alpha
+    # This isolates the idiosyncratic component of returns from market-wide movements
+    res_ret = ret - beta * mkt_ret
+    
+    # 3. Build a liquidity-based anomaly metric (Amihud proxy)
+    # Amihud = |res_ret| / volume. High liquidity pressure often predicts mean reversion.
+    # Using volume + 1 to avoid division by zero.
+    amihud = abs(res_ret) / (v + 1)
+    
+    # 4. Smooth the liquidity signal to reduce churn (turnover reduction strategy)
+    # EMA with span 60 bars (approx. 6 days) balances persistence with reactivity.
+    smoothed_factor = EMA(amihud, 60)
+    
+    # 5. Return cross-sectional rank as the final signal.
+    # Ranking ensures the factor is distribution-invariant and fits the long-only book harness.
+    return RANK(smoothed_factor)
```

