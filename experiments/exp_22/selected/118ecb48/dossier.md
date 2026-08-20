# Фактор `118ecb48` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant price and volume data for cross-sectional processing
    # Using high, low, and adj_close to compute volatility and price trends
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
    trend = IMAX(h, 30) / 30

    # 2. Microstructure Signal: Parkinson Range volatility as a proxy for intraday price discovery
    # This captures price range extremes, providing more robust information than VWAP-based proxies
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    micro_signal = RANK(parkinson)

    # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
    # This dampens signal intensity for high-risk assets, improving risk-adjusted performance
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaling = 1.0 / (vol + 1e-9)

    # 4. Composite signal creation
    # Combining trend and microstructure signals, then weighting by volatility
    # We subtract the micro_signal to counteract momentum overshoot
    raw_signal = (RANK(trend) - micro_signal) * vol_scaling

    # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
    # 10-bar DECAYLINEAR increases responsiveness compared to the 20-bar EMA, 
    # essential for correcting the high autocorrelation of the parent lineage.
    return DECAYLINEAR(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8091 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9167 | она же до штрафа за оборот |
| `rank_ic` | +0.0292 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1934 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3665 | RankICIR на окне допуска |
| `sharpe_val` | +1.0998 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2734 | Calmar там же |
| `mdd_val` | +0.2807 | максимальная просадка там же |
| `b2_sharpe` | +2.4892 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4110 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0969 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.0528 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9753 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9983 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d7b8784c`; explore=`c09ca2de`; inspirations=`d8871087`, `3d54fa63`

## Why this mutation
The current factor suffers from extreme signal persistence (0.996 autocorr) and high turnover costs, leading to poor Martin ratio performance. By replacing the simple 20-bar EMA with a more responsive 10-bar DECAYLINEAR decay and introducing a Parkinson range volatility component to capture intraday noise, we expect to improve signal sensitivity and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor has an extremely high rank autocorrelation (0.996), leading to excessive signal persistence and poor Martin ratio. Introduce a faster-moving component or reduce the EMA window (currently 20) to increase signal responsiveness.
- [turnover_optimization][fragile][medium]: Annual signal turnover is 15.7, exceeding the threshold for optimal turnover costs (~10). Reducing the persistence of the EMA or adding mean-reversion components will lower turnover and improve net fitness.
- [strategy_mutation][beneficial][medium]: The current microstructure proxy (vw / c) - 1.0 is additive to the trend signal. Replace or complement this with a more robust micro-measure like Amihud illiquidity or Parkinson range volatility to enhance unique information.

## Concrete changes from the parent
1. **Replaced the 20-bar EMA smoothing with a 10-bar DECAYLINEAR to increase signal responsiveness and reduce autocorrelation.** — High factor autocorrelation leads to excessive signal persistence and poor responsiveness to new information, which is penalized by the fitness function. A shorter DECAYLINEAR window improves responsiveness and lowers turnover.
2. **Replaced the (vw/c)-1 microstructure proxy with a Parkinson Range volatility signal.** — Parkinson Range (log(high/low)^2) is a more robust estimator of intraday volatility and microstructure friction than a simple VWAP/Close ratio, providing a better noise filter in cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `118ecb48` | 6 | evolved | +2.8091 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d7b8784c.py
+++ child/118ecb48.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, TS_STD, EMA, RANK
+from helper import IMAX, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking relevant price and volume data for cross-sectional processing
-    # Using adj_close, high, and vwap for identifying trends and microstructure friction
+    # Using high, low, and adj_close to compute volatility and price trends
     h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
     # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
-    # Shortening the window to 30 from 60 to capture more reactive price behavior
     trend = IMAX(h, 30) / 30
 
-    # 2. Microstructure Signal: VWAP/Close ratio as a proxy for liquidity-driven deviations
-    # This captures short-term price pressure relative to the daily volume-weighted average
-    micro_signal = (vw / c) - 1.0
+    # 2. Microstructure Signal: Parkinson Range volatility as a proxy for intraday price discovery
+    # This captures price range extremes, providing more robust information than VWAP-based proxies
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    micro_signal = RANK(parkinson)
 
     # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
-    # This dampens the signal intensity for high-risk assets, improving risk-adjusted returns
+    # This dampens signal intensity for high-risk assets, improving risk-adjusted performance
     vol = TS_STD(ret, 20).replace(0.0, np.nan)
     vol_scaling = 1.0 / (vol + 1e-9)
 
     # 4. Composite signal creation
-    # Combining trend and microstructure signals then weighting by volatility
-    raw_signal = (RANK(trend) - RANK(micro_signal)) * vol_scaling
+    # Combining trend and microstructure signals, then weighting by volatility
+    # We subtract the micro_signal to counteract momentum overshoot
+    raw_signal = (RANK(trend) - micro_signal) * vol_scaling
 
     # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
-    # An EMA window of 20 helps keep the ranking persistent enough to avoid excessive trading
-    # but responsive enough to improve on the 0.944 autocorr of the parent factor
-    return EMA(raw_signal, 20)+    # 10-bar DECAYLINEAR increases responsiveness compared to the 20-bar EMA, 
+    # essential for correcting the high autocorrelation of the parent lineage.
+    return DECAYLINEAR(raw_signal, 10)
```

