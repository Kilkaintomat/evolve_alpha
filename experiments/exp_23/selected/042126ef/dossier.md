# Фактор `042126ef` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data
    # Using adj_close and vwap to measure price-volume divergence
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Calculate price-VWAP divergence (20-day moving average)
    # Divergence from VWAP helps identify stocks trading away from average liquidity price
    divergence = (c / v - 1).rolling(20).mean()
    
    # 2. Add volume weight to prioritize trend conviction
    # Normalizing volume by a 60-day mean identifies abnormal liquidity influx
    vol_norm = vol / TS_MEAN(vol, 60)
    raw_signal = divergence * vol_norm
    
    # 3. Smooth with a moderate DECAYLINEAR window (60-day)
    # Shorter window than before to improve responsiveness and reduce autocorrelation
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 4. Final cross-sectional ZSCORE to standardize the output
    # Ensures market neutrality and robustness to cross-sectional outliers
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8510 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8679 | она же до штрафа за оборот |
| `rank_ic` | +0.0202 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3104 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1840 | RankICIR на окне допуска |
| `sharpe_val` | +0.4920 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7937 | Calmar там же |
| `mdd_val` | +0.2965 | максимальная просадка там же |
| `b2_sharpe` | +0.0116 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0046 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0299 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.7433 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9991 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9774 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd6c82fe`; explore=`daebda2b`; inspirations=`10e6b45d`, `c49d9ad1`

## Why this mutation
The current momentum-based mechanism exhibits high style correlation and excessive autocorrelation. By introducing a volume-price divergence signal (VWAP-close deviation) and shortening the smoothing window, we increase responsiveness and reduce redundancy.

## Insights used
- [strategy_mutation] (beneficial) (high)
- [mechanism_overshadowing] (rigid) (high)
- [signal_tuning] (beneficial) (high)

## Concrete changes from the parent
1. **Replaced the redundant 120-day momentum signal with a shorter-horizon VWAP-price divergence mechanism (20-day horizon).** — This reduces style overlap with standard momentum factors (style_max_corr) and improves responsiveness to microstructure shifts, directly addressing the high autocorrelation observed in the parent.
2. **Added a volume-weighted liquidity filter (VWAP-close ratio) to prioritize names with persistent trend alignment.** — Incorporating volume-price interactions adds a structural alpha source that supplements pure momentum, helping differentiate the factor from simple clones.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `042126ef` | 5 | evolved | +1.8510 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bd6c82fe` | 4 | evolved | +1.8891 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bd6c82fe.py
+++ child/042126ef.py
@@ -1,31 +1,28 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, RANK, DECAYLINEAR, TS_MEAN, ZSCORE
+from helper import DECAYLINEAR, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using adj_close for momentum calculations to account for corporate actions
+    # Unstack core price and volume data
+    # Using adj_close and vwap to measure price-volume divergence
     c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-
-    # 1. Residual Momentum (120-day window)
-    # Reduces sensitivity to short-term noise and market beta
-    beta = REGBETA(ret, mkt, 252)
-    resid_ret = ret - beta.shift(1) * mkt
-    momentum = resid_ret.rolling(120).mean()
-
-    # 2. Volume-weighted Liquidity Pressure
-    # Normalize volume to identify abnormal trading activity that validates price moves
+    
+    # 1. Calculate price-VWAP divergence (20-day moving average)
+    # Divergence from VWAP helps identify stocks trading away from average liquidity price
+    divergence = (c / v - 1).rolling(20).mean()
+    
+    # 2. Add volume weight to prioritize trend conviction
+    # Normalizing volume by a 60-day mean identifies abnormal liquidity influx
     vol_norm = vol / TS_MEAN(vol, 60)
-    signal_raw = momentum * vol_norm
-
-    # 3. Smoothing to reduce turnover
-    # 150-day DECAYLINEAR window ensures low rank autocorrelation
-    smoothed = DECAYLINEAR(signal_raw, 150)
-
-    # 4. Final cross-sectional normalization
-    # ZSCORE ensures the factor is neutral across the cross-section
+    raw_signal = divergence * vol_norm
+    
+    # 3. Smooth with a moderate DECAYLINEAR window (60-day)
+    # Shorter window than before to improve responsiveness and reduce autocorrelation
+    smoothed = DECAYLINEAR(raw_signal, 60)
+    
+    # 4. Final cross-sectional ZSCORE to standardize the output
+    # Ensures market neutrality and robustness to cross-sectional outliers
     return ZSCORE(smoothed)
```

