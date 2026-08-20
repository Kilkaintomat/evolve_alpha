# Фактор `ddc75e18` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    ret = adj_c.pct_change(fill_method=None)

    # Beta-neutralize returns to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Calculate VWAP-to-Close liquidity pressure
    # This captures whether the stock ends the day stronger or weaker than its average trade price
    pressure = (c - vwap) / vwap

    # Combine the residual return with the pressure metric to identify volume-liquidity anomalies
    # The interaction captures price-volume divergence
    signal = resid_ret * pressure

    # Apply DECAYLINEAR to smooth the factor and reduce excessive daily turnover
    # This stabilizes the ranking and minimizes the turnover penalty component of fitness
    smoothed_signal = DECAYLINEAR(signal, 50)

    # Return the cross-sectional rank of the smoothed signal
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8094 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3016 | она же до штрафа за оборот |
| `rank_ic` | +0.0030 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6251 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0480 | RankICIR на окне допуска |
| `sharpe_val` | +0.1684 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0229 | Calmar там же |
| `mdd_val` | +0.5412 | максимальная просадка там же |
| `b2_sharpe` | -1.5514 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4139 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0008 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +444.3968 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9459 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7688 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`cee72b8c`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I am combining the volatility-aware mechanism from Parent 1 with the liquidity-pressure insights derived from volume-weighted deviations. By introducing beta-neutralization and smoothing the signal with a decay function, I address the high turnover penalty observed in both parents while improving cross-sectional stability.

## Insights used
- [strategy_mutation][harmful][high]: The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- [turnover_optimization][fragile][medium]: High turnover (823.9) signals excessive reactivity. Apply a decay function (DECAYLINEAR) to the final output to retain more persistence in the rankings and lower the turnover regularizer.
- [strategy_mutation][beneficial][high]: Incorporate a price-volume interaction by using VWAP-to-close deviation, which captures intraday liquidity pressure and is less prone to extreme turnover than volume-only factors.

## Concrete changes from the parent
1. **Beta-neutralized the price series using a 250-bar rolling beta estimate.** — Subtracting the market component (REGBETA * mkt_ret) reduces exposure to index movements, ensuring that the factor ranks stocks based on idiosyncratic performance as requested by the fitness function.
2. **Integrated VWAP-to-close liquidity pressure with a DECAYLINEAR smoothing filter.** — VWAP-to-close deviations capture intraday liquidity stress more effectively than pure volume metrics, while DECAYLINEAR reduces signal churn, directly addressing the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ddc75e18` | 2 | evolved | -0.8094 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/ddc75e18.py
@@ -1,12 +1,30 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Extract pricing, volume, and market context data
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = adj_c.pct_change(fill_method=None)
+
+    # Beta-neutralize returns to focus on idiosyncratic signals
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # Calculate VWAP-to-Close liquidity pressure
+    # This captures whether the stock ends the day stronger or weaker than its average trade price
+    pressure = (c - vwap) / vwap
+
+    # Combine the residual return with the pressure metric to identify volume-liquidity anomalies
+    # The interaction captures price-volume divergence
+    signal = resid_ret * pressure
+
+    # Apply DECAYLINEAR to smooth the factor and reduce excessive daily turnover
+    # This stabilizes the ranking and minimizes the turnover penalty component of fitness
+    smoothed_signal = DECAYLINEAR(signal, 50)
+
+    # Return the cross-sectional rank of the smoothed signal
+    return RANK(smoothed_signal)
```

