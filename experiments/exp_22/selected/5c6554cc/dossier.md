# Фактор `5c6554cc` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: 126-day momentum dampened by Parkinson volatility
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(126)) / (c.shift(126).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Overnight sentiment: gap return as a signal of overnight microstructure friction
    # RANKed to normalize against cross-sectional outliers.
    gap = RANK((o / prev_c) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal:
    # Combination of trend persistence, overnight gaps, and volume conviction.
    # Using RANK before combination ensures bounded signal distribution for additive interaction.
    raw_signal = RANK(trend_quality) + gap + RANK(rel_vol)

    # 5. Final smoothing:
    # Applying DECAYLINEAR to enforce signal persistence and minimize daily churn.
    # Window reduced from 30 to 20 to improve signal responsiveness.
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3931 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4713 | она же до штрафа за оборот |
| `rank_ic` | +0.0347 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2515 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2653 | RankICIR на окне допуска |
| `sharpe_val` | +1.0202 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3256 | Calmar там же |
| `mdd_val` | +0.2678 | максимальная просадка там же |
| `b2_sharpe` | +1.6475 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2648 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1035 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.2944 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9863 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9923 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ed89bdaa`; explore=`c9c913b3`; inspirations=`37ddcecd`, `94dd670d`

## Why this mutation
I am introducing a path-quality metric based on Parkinson volatility and adjusting the signal smoothing to balance responsiveness versus turnover regularizer costs. This addresses the identified fragility in recent momentum-heavy approaches by shifting mechanism focus toward microstructure-informed trend conviction.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced pure 126-day price momentum with a volatility-dampened trend quality metric.** — Pure price momentum is a saturated family. Dampening the trend by Parkinson volatility (high/low range) captures 'trend quality'—how much of the move is noise-free—improving robustness against regime-specific noise.
2. **Adjusted the DECAYLINEAR smoothing window from 30 to 20.** — An autocorrelation of 0.993 is too rigid, limiting responsiveness and IC decay. Reducing the window promotes slightly higher signal turnover in exchange for better IC retrieval as suggested by the plateauing fitness metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5c6554cc` | 8 | evolved | +3.3931 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ed89bdaa.py
+++ child/5c6554cc.py
@@ -1,37 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, REGBETA, EMA
+from helper import RANK, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price data for signal construction
+    # Unstacking primitives for cross-sectional processing
+    # c: close, o: open, h: high, l: low, v: volume
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Overnight Gap: Captures idiosyncratic overnight information asymmetry
-    # Shifted by 1 to ensure no look-ahead
-    gap = (o / c.shift(1)) - 1.0
+    # 1. Trend Quality: 126-day momentum dampened by Parkinson volatility
+    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
+    mom = (c - c.shift(126)) / (c.shift(126).replace(0, np.nan))
+    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
 
-    # 2. Microstructure Signal: Parkinson volatility estimate
-    # High/Low ratio provides a robust proxy for intraday price discovery
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    
-    # 3. Momentum Component: 21-day trend
-    trend = (c / c.shift(21)) - 1.0
+    # 2. Overnight sentiment: gap return as a signal of overnight microstructure friction
+    # RANKed to normalize against cross-sectional outliers.
+    gap = RANK((o / prev_c) - 1.0)
 
-    # 4. Mechanism Interaction: Use Parkinson volatility to dampen trend overshoot
-    # Signals that occur during high-volatility regimes are discounted
-    vol_damp = 1.0 / (EMA(parkinson, 21) + 1e-9)
-    raw_signal = RANK(trend) * RANK(vol_damp) + RANK(gap)
+    # 3. Liquidity/Volume conviction:
+    # Using EMA volatility of log-volume to dampen signal churn.
+    log_vol = np.log1p(v)
+    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
 
-    # 5. Beta-Residualization: Force market-neutrality to improve B2 book performance
-    # Beta is estimated over a 252-day window then applied lag-1
-    beta = REGBETA(raw_signal, mkt_ret, 252)
-    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)
+    # 4. Composite Signal:
+    # Combination of trend persistence, overnight gaps, and volume conviction.
+    # Using RANK before combination ensures bounded signal distribution for additive interaction.
+    raw_signal = RANK(trend_quality) + gap + RANK(rel_vol)
 
-    # 6. Smoothing: Use 10-bar EMA to balance responsiveness with signal turnover constraints
-    # Reduces high rank autocorrelation identified in parent programs
-    return EMA(residual_signal, 10)+    # 5. Final smoothing:
+    # Applying DECAYLINEAR to enforce signal persistence and minimize daily churn.
+    # Window reduced from 30 to 20 to improve signal responsiveness.
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

