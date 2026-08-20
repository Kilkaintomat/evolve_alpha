# Фактор `457cf0db` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)
    
    # Intraday momentum component: 1-day overnight gap relative to yesterday's close
    # This captures overnight sentiment drift, a distinct alpha source from channel momentum
    gap = (o - prev_c) / prev_c
    
    # Channel momentum component: normalized position in the 20-day high-low range
    # Range scaling (TS_MAX-TS_MIN) provides a normalized position in recent price action
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # Volume pressure: relative abnormal volume with signed power scaling
    # SIGNEDPOWER(..., 0.5) dampens extreme volume spikes which often cause erratic signal turnover
    vol_norm = v / EMA(v, 60)
    v_factor = SIGNEDPOWER(vol_norm, 0.5)
    
    # Combine components: correlation of channel position vs abnormal volume, augmented by gap
    # Window 10 provides a balance between responsiveness and stability
    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + RANK(gap)
    
    # Smoothing the signal with DECAYLINEAR to lower transaction costs
    # This reduces signal turnover while preserving the directional alpha captured above
    smoothed_alpha = DECAYLINEAR(alpha, 10)
    
    # Scaling by Parkinson volatility (high-low range volatility) to improve risk-adjusted consistency
    # Parkinson range is a more stable volatility estimator for intraday-sensitive strategies
    parkinson_vol = (TS_MAX(h, 20) - TS_MIN(lo, 20)) / c
    return smoothed_alpha / parkinson_vol.replace(0.0, np.nan)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0771 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2156 | она же до штрафа за оборот |
| `rank_ic` | +0.0122 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7421 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1561 | RankICIR на окне допуска |
| `sharpe_val` | +0.6400 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9318 | Calmar там же |
| `mdd_val` | +0.2806 | максимальная просадка там же |
| `b2_sharpe` | +0.7579 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0997 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0796 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.4024 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9520 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9977 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`26662550`; explore=`653beeb9`; inspirations=`d6dca84c`, `9e59c094`

## Why this mutation
I am introducing a hybrid mechanism that combines the robust price-channel momentum from Parent 2 with a new intraday-gap component and non-linear volume scaling to address the poor RankIC and high turnover. By incorporating the overnight gap (open/prev_close) and replacing standard volatility scaling with a range-based Parkinson estimator, I aim to improve tail-risk sensitivity while keeping the signal responsive but smooth.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Integration of an intraday-gap component and structural refinement of price-volume dynamics.** — Adding overnight gap information helps capture microstructure information that is often lost in purely daily return-based signals, and the non-linear volume weighting (SIGNEDPOWER) suppresses outliers that inflate signal turnover.
2. **Replacement of standard volatility scaling with a range-based Parkinson range volatility estimator.** — Range-based estimators are more robust to intraday price patterns compared to standard deviation on close-to-close returns, which helps stabilize risk-adjusted rankings and improves the Martin recency metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `457cf0db` | 3 | evolved | +1.0771 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26662550.py
+++ child/457cf0db.py
@@ -1,19 +1,40 @@
-"""Alpha#2 (Kakushadze 2016): (-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / open)), 6)).
-
-Data: open, close, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from helper import RANK, DELTA, TS_CORR, LOG
-
+from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    a = RANK(DELTA(LOG(v), 2))  # ранг 2-дн. изменения лог-объёма
-    b = RANK((c - o) / o)  # ранг внутридневной доходности
-    return -1.0 * TS_CORR(a, b, 6)  # минус 6-дн. корреляция рангов объёма и доходности+    # Unstacking core data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
+    
+    # Intraday momentum component: 1-day overnight gap relative to yesterday's close
+    # This captures overnight sentiment drift, a distinct alpha source from channel momentum
+    gap = (o - prev_c) / prev_c
+    
+    # Channel momentum component: normalized position in the 20-day high-low range
+    # Range scaling (TS_MAX-TS_MIN) provides a normalized position in recent price action
+    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
+    pos = (c - TS_MIN(lo, 20)) / rng
+    
+    # Volume pressure: relative abnormal volume with signed power scaling
+    # SIGNEDPOWER(..., 0.5) dampens extreme volume spikes which often cause erratic signal turnover
+    vol_norm = v / EMA(v, 60)
+    v_factor = SIGNEDPOWER(vol_norm, 0.5)
+    
+    # Combine components: correlation of channel position vs abnormal volume, augmented by gap
+    # Window 10 provides a balance between responsiveness and stability
+    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + RANK(gap)
+    
+    # Smoothing the signal with DECAYLINEAR to lower transaction costs
+    # This reduces signal turnover while preserving the directional alpha captured above
+    smoothed_alpha = DECAYLINEAR(alpha, 10)
+    
+    # Scaling by Parkinson volatility (high-low range volatility) to improve risk-adjusted consistency
+    # Parkinson range is a more stable volatility estimator for intraday-sensitive strategies
+    parkinson_vol = (TS_MAX(h, 20) - TS_MIN(lo, 20)) / c
+    return smoothed_alpha / parkinson_vol.replace(0.0, np.nan)
```

