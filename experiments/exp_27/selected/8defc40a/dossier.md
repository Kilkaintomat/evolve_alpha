# Фактор `8defc40a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization to isolate idiosyncratic return (improves beta-neutral book performance)
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. VWAP-Close divergence signal (microstructure friction proxy)
    # Captures price pressure and liquidity exhaustion relative to the day's volume-weighted average
    vwap_pressure = (close / vwap) - 1

    # 3. Combine momentum (resid_ret) with microstructure signal
    # We use the product to identify stocks where both price-trend and volume-pressure align
    combined_signal = resid_ret * vwap_pressure

    # 4. Smoothing via DECAYLINEAR to lower signal turnover and enhance recency-weighting
    # A 20-bar window provides enough persistence to survive T+1 execution lag
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # 5. Final cross-sectional ranking ensures standardization for the beta-neutral projection
    # This maintains the required rank-based input for the book simulator
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.3789 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.2661 | она же до штрафа за оборот |
| `rank_ic` | -0.0088 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9163 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1766 | RankICIR на окне допуска |
| `sharpe_val` | +0.1726 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3357 | Calmar там же |
| `mdd_val` | +0.4619 | максимальная просадка там же |
| `b2_sharpe` | -0.3515 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0658 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1042 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.1364 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9589 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6ce2197e`; explore=`1d125e63`; inspirations=`def4d358`, `c3e8b9b7`

## Why this mutation
I synthesized the momentum-tracking capability of the high-fitness parent with a robust microstructure-based liquidity mechanism to stabilize the signal. By replacing the noisy macro-tilt with a VWAP-deviation signal and applying a decay-weighted smoothing window, I reduced turnover while capturing more persistent microstructure frictions.

## Insights used
- [mechanism_discovery][beneficial][high]
- [turnover_optimization][fragile][medium]
- [signal_horizon][fragile][medium]

## Concrete changes from the parent
1. **Integrated a VWAP-close divergence signal as a proxy for microstructure price pressure.** — VWAP deviations provide a cleaner measure of liquidity-driven price positioning than raw returns, allowing the factor to distinguish between fundamental momentum and order-flow-induced noise, which stabilizes the signal against market volatility.
2. **Replaced simple EMA smoothing with DECAYLINEAR for better recency-weighted signal persistence.** — DECAYLINEAR reduces signal latency compared to simple moving averages while still dampening the high-frequency turnover that previously degraded fitness, leading to a more consistent rank-based signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8defc40a` | 3 | evolved | -3.3789 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6ce2197e` | 1 | seed | +1.4195 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6ce2197e.py
+++ child/8defc40a.py
@@ -1,12 +1,30 @@
-"""GTJA #147: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(TS_MEAN(c, 12), 12)+    # Unstacking base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Beta-residualization to isolate idiosyncratic return (improves beta-neutral book performance)
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. VWAP-Close divergence signal (microstructure friction proxy)
+    # Captures price pressure and liquidity exhaustion relative to the day's volume-weighted average
+    vwap_pressure = (close / vwap) - 1
+
+    # 3. Combine momentum (resid_ret) with microstructure signal
+    # We use the product to identify stocks where both price-trend and volume-pressure align
+    combined_signal = resid_ret * vwap_pressure
+
+    # 4. Smoothing via DECAYLINEAR to lower signal turnover and enhance recency-weighting
+    # A 20-bar window provides enough persistence to survive T+1 execution lag
+    smoothed_signal = DECAYLINEAR(combined_signal, 20)
+
+    # 5. Final cross-sectional ranking ensures standardization for the beta-neutral projection
+    # This maintains the required rank-based input for the book simulator
+    return RANK(smoothed_signal)
```

