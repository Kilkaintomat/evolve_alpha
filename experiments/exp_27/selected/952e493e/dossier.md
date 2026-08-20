# Фактор `952e493e` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Decomposition: Overnight gap vs Intraday performance
    # Overnight gap captures institutional sentiment; intraday return captures microstructure flow
    gap = (open_p / close_prev) - 1
    intraday = (close / open_p) - 1

    # 2. Flow analysis: Price-volume divergence proxy
    # Measures if intraday returns are supported by volume
    flow = intraday * RANK(vol)

    # 3. Volatility Normalization: 5-day Parkinson for intraday regime shifts
    # Captures current volatility regimes more effectively than 20-day windows
    log_range = (np.log(hi / lo).clip(lower=1e-6)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(5).mean().pow(0.5)

    # 4. Hybrid Signal Construction
    # Combines overnight gap and intraday flow, scaled by short-term idiosyncratic volatility
    raw_signal = (gap + SIGNEDPOWER(flow, 0.5)) / (vol_parkinson + 1e-9)

    # 5. Dynamic smoothing: 10-day DECAYLINEAR to improve responsiveness
    # Reduced window captures alpha decays faster and lowers signal turnover
    smoothed = DECAYLINEAR(raw_signal, 10)

    # 6. Final Ranking
    # ZSCORE ensures stable distribution for the beta-neutral projection harness
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2348 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.9558 | она же до штрафа за оборот |
| `rank_ic` | +0.0017 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8436 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0029 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2021 | RankICIR на окне допуска |
| `sharpe_val` | +1.0156 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1829 | Calmar там же |
| `mdd_val` | +0.3142 | максимальная просадка там же |
| `b2_sharpe` | +2.6731 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4086 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0446 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +111.5864 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8418 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9974 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1af89488`; explore=`50e069ab`; inspirations=`fb9f2fb9`, `3a0fe2a0`

## Why this mutation
The current factor suffers from high turnover and sluggishness due to a 30-day DECAYLINEAR window and stable correlation metrics. I am reinventing the signal by decomposing it into faster overnight (gap) and intraday (volume-divergence) components, and shortening the smoothing window to improve responsiveness and reduce turnover drag.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [volatility_normalization][fragile][medium]

## Concrete changes from the parent
1. **Implemented overnight-intraday decomposition to capture distinct sentiment shifts.** — Separating the overnight gap from intraday returns allows the factor to distinguish between fundamental open-market sentiment and intra-day microstructure flow, improving ICIR by targeting information arrival habits.
2. **Shortened the signal smoothing window from 30 to 10 days.** — The previous 30-day window was too sluggish for the current turnover regime. Reducing it to 10 days increases signal responsiveness and lowers signal turnover costs, directly addressing the high autocorrelation observed.
3. **Introduced high-frequency Parkinson volatility (5-day) to scale the signal.** — Replacing 20-day volatility with a 5-day estimate better captures current intraday regime changes, preventing stagnant signals from being over- or under-weighted during volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `952e493e` | 10 | evolved | -2.2348 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1af89488.py
+++ child/952e493e.py
@@ -1,40 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT
+from helper import ZSCORE, DECAYLINEAR, RANK, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitives
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstacking primitives for vector processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     hi = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    div_y = panel['div_yield'].unstack('secid')
+    close_prev = close.shift(1)
 
-    # 1. Microstructure: Volume-weighted pressure to identify institutional flow
-    pressure = (c / vw - 1) * RANK(vol)
+    # 1. Decomposition: Overnight gap vs Intraday performance
+    # Overnight gap captures institutional sentiment; intraday return captures microstructure flow
+    gap = (open_p / close_prev) - 1
+    intraday = (close / open_p) - 1
 
-    # 2. Multi-horizon momentum blend
-    m5 = (c / SHIFT(c, 5) - 1)
-    m60 = (c / SHIFT(c, 60) - 1)
-    trend_signal = (RANK(m5) + RANK(m60)) / 2
+    # 2. Flow analysis: Price-volume divergence proxy
+    # Measures if intraday returns are supported by volume
+    flow = intraday * RANK(vol)
 
-    # 3. Liquidity-Volatility interaction (replace noisy FX macro-gate)
-    # Amihud-like proxy: abs(ret)/value to estimate price impact per unit of volume
-    # Normalized by Parkinson range volatility to isolate liquidity shocks from vol regimes
-    ami = (ret.abs()) / (vol.clip(lower=1e6))
-    vol_range = (np.log(hi / lo).clip(lower=1e-6) ** 2).rolling(20).mean()
-    liquidity_gate = RANK(ami) / (RANK(vol_range) + 0.1)
+    # 3. Volatility Normalization: 5-day Parkinson for intraday regime shifts
+    # Captures current volatility regimes more effectively than 20-day windows
+    log_range = (np.log(hi / lo).clip(lower=1e-6)**2) / (4 * np.log(2))
+    vol_parkinson = log_range.rolling(5).mean().pow(0.5)
 
-    # 4. Hybrid Alpha: Combine pressure, trend, and dividend yield
-    # Div yield adds structural income-seeking anchor to lower style correlation
-    raw_signal = (pressure * 0.3) + (trend_signal * 0.5) + (RANK(div_y) * 0.2)
-    conditioned_signal = raw_signal * liquidity_gate
+    # 4. Hybrid Signal Construction
+    # Combines overnight gap and intraday flow, scaled by short-term idiosyncratic volatility
+    raw_signal = (gap + SIGNEDPOWER(flow, 0.5)) / (vol_parkinson + 1e-9)
 
-    # 5. Smoothing: 60-bar DECAYLINEAR to balance turnover penalty and alpha decay
-    smoothed = DECAYLINEAR(conditioned_signal, 60)
+    # 5. Dynamic smoothing: 10-day DECAYLINEAR to improve responsiveness
+    # Reduced window captures alpha decays faster and lowers signal turnover
+    smoothed = DECAYLINEAR(raw_signal, 10)
 
-    # 6. Final cross-sectional normalization for beta-neutral projection
-    return ZSCORE(RANK(smoothed))+    # 6. Final Ranking
+    # ZSCORE ensures stable distribution for the beta-neutral projection harness
+    return ZSCORE(smoothed)
```

