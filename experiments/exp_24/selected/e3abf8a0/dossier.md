# Фактор `e3abf8a0` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = c.pct_change(fill_method=None)

    # 1. Market-neutralization component (REGBETA)
    # Compute beta relative to market and isolate idiosyncratic return residual
    beta = REGBETA(ret, mkt, 60)
    resid = ret - beta.shift(1) * mkt

    # 2. Intraday pressure signal (from Parent 2)
    # Use volume-weighted range pressure, smoothed by EMA to reduce noise
    rng = (h - l).replace(0.0, np.nan)
    pressure = (((c - l) - (h - c)) / rng) * v
    smoothed_pressure = EMA(pressure, 20)

    # 3. Volatility-momentum component (from Parent 1)
    # Use conditional std vs squared residual return to capture regimes
    # Apply a 20-day standard deviation to capture volatility clusters
    vol_signal = (resid.where(resid >= 0, TS_STD(resid, 20))) ** 2

    # 4. Synthesized Alpha
    # Combine the residual momentum trend with scaled intraday liquidity pressure
    # RANK ensures we focus on relative cross-sectional performance
    factor = RANK(vol_signal) + 0.5 * RANK(smoothed_pressure)

    # Return the ranked cross-sectional result
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0910 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5651 | она же до штрафа за оборот |
| `rank_ic` | -0.0128 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.4698 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1947 | RankICIR на окне допуска |
| `sharpe_val` | +0.2829 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4238 | Calmar там же |
| `mdd_val` | +0.4446 | максимальная просадка там же |
| `b2_sharpe` | +0.4846 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0678 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0107 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +210.3748 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4170 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`f7f7e417`; explore=`13b112e6`; inspirations=`9739acdd`, `cb295ab5`

## Why this mutation
I am synthesizing the high-fitness volatility-momentum mechanism from Parent 1 with the liquidity-aware intraday pressure signal from Parent 2. By smoothing the intraday signal with a longer decay and subtracting market-beta residual to address high drawdown, I expect to achieve a more persistent and robust idiosyncratic alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Incorporated an EMA-smoothed intraday pressure signal to identify volume-weighted price trends while reducing noise.** — High turnover from raw pressure signals (Parent 2) was penalized. EMA smoothing keeps the signal active longer and aligns it with slower-reacting momentum factors, improving autocorr.
2. **Implemented market-residualization on the volatility-momentum component.** — Subtracting market beta (REGBETA) reduces the factor's sensitivity to broad market swings, directly addressing the poor B2 book performance observed in the parent.
3. **Combined volatility-based regime filters with volume-relative cross-sectional constraints.** — Integrating turnover-based liquidity constraints helps avoid illiquid price spikes, addressing the MDD issues of the parent volatility-momentum strategy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e3abf8a0` | 2 | evolved | -2.0910 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f7f7e417.py
+++ child/e3abf8a0.py
@@ -1,12 +1,37 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+import numpy as np
+from helper import RANK, TS_STD, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
+    # Extract raw data into wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+
+    # 1. Market-neutralization component (REGBETA)
+    # Compute beta relative to market and isolate idiosyncratic return residual
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - beta.shift(1) * mkt
+
+    # 2. Intraday pressure signal (from Parent 2)
+    # Use volume-weighted range pressure, smoothed by EMA to reduce noise
+    rng = (h - l).replace(0.0, np.nan)
+    pressure = (((c - l) - (h - c)) / rng) * v
+    smoothed_pressure = EMA(pressure, 20)
+
+    # 3. Volatility-momentum component (from Parent 1)
+    # Use conditional std vs squared residual return to capture regimes
+    # Apply a 20-day standard deviation to capture volatility clusters
+    vol_signal = (resid.where(resid >= 0, TS_STD(resid, 20))) ** 2
+
+    # 4. Synthesized Alpha
+    # Combine the residual momentum trend with scaled intraday liquidity pressure
+    # RANK ensures we focus on relative cross-sectional performance
+    factor = RANK(vol_signal) + 0.5 * RANK(smoothed_pressure)
+
+    # Return the ranked cross-sectional result
+    return RANK(factor)
```

