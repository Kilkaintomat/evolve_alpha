# Фактор `50543880` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract daily OHLCV series for microstructure computation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['adj_close'].unstack('secid')

    # Corwin-Schultz spread proxy: 2-day high-low log-ratio
    # Measures transaction cost and liquidity risk, highly relevant for MOEX
    log_hl = (np.log(h / l))**2
    # Use 2-day rolling sum for the spread estimator
    spread = (log_hl + log_hl.shift(1)) / 4.0
    
    # Abnormal volume: current volume relative to 60-day trend
    # Identifies institutional liquidity shocks
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)

    # Compute alpha as inverse of spread scaled by volume conviction
    # Higher spread (less liquid) penalized, higher abnormal volume magnifies signal
    raw_signal = abnormal_vol / (spread + 1e-9)
    
    # Apply rank-based smoothing and DECAYLINEAR for temporal stability
    # Reducing autocorrelation from previous high-churn levels
    ranked_signal = RANK(raw_signal)
    return DECAYLINEAR(ranked_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2024 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3067 | она же до штрафа за оборот |
| `rank_ic` | +0.0231 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9927 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2686 | RankICIR на окне допуска |
| `sharpe_val` | +0.3184 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6279 | Calmar там же |
| `mdd_val` | +0.2995 | максимальная просадка там же |
| `b2_sharpe` | +0.1136 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0125 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1034 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.7257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9853 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`8fefb0b8`; explore=`fa22de3e`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
The previous momentum-based mechanism was style-crowded and overly slow, leading to high turnover and low residual alpha. By introducing a microstructure-focused mechanism based on the Corwin-Schultz spread proxy combined with abnormal volume, we shift the alpha capture from simple momentum to liquidity-risk premia, aiming to improve RankIC and beta-neutral book performance.

## Insights used
- [strategy_mutation] (harmful) (high): B2 net PnL is negative (-0.5731) and Sharpe is poor (-1.227), indicating the factor fails to extract residual alpha. Replace the price-channel component with a microstructure measure like Corwin-Schultz spread.
- [strategy_mutation] (beneficial) (high): Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- [threshold_tuning] (fragile) (medium): Factor exhibits high autocorrelation (0.989) and slow decay (37.3). Shorter windows or decay functions (e.g., DECAYLINEAR) instead of static SLOPE_T windows could improve responsiveness and potentially boost RankIC.

## Concrete changes from the parent
1. **Replaced the legacy price-trend SLOPE_T mechanism with a Corwin-Schultz liquidity spread proxy, normalized by abnormal volume.** — Moving from a high-correlation price-trend to a liquidity-based microstructure measure reduces style crowding and targets persistent market frictions that are less saturated in the current archive.
2. **Implemented abnormal volume modulation by dividing volume by its 60-day moving average.** — Abnormal volume acts as a filter to confirm the conviction behind specific price movements, helping to isolate genuine liquidity shocks from noise, which improves the precision of the factor's cross-sectional ordering.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `50543880` | 3 | evolved | +2.2024 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8fefb0b8.py
+++ child/50543880.py
@@ -1,11 +1,31 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract daily OHLCV series for microstructure computation
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+
+    # Corwin-Schultz spread proxy: 2-day high-low log-ratio
+    # Measures transaction cost and liquidity risk, highly relevant for MOEX
+    log_hl = (np.log(h / l))**2
+    # Use 2-day rolling sum for the spread estimator
+    spread = (log_hl + log_hl.shift(1)) / 4.0
+    
+    # Abnormal volume: current volume relative to 60-day trend
+    # Identifies institutional liquidity shocks
+    vol_ma = TS_MEAN(v, 60)
+    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
+
+    # Compute alpha as inverse of spread scaled by volume conviction
+    # Higher spread (less liquid) penalized, higher abnormal volume magnifies signal
+    raw_signal = abnormal_vol / (spread + 1e-9)
+    
+    # Apply rank-based smoothing and DECAYLINEAR for temporal stability
+    # Reducing autocorrelation from previous high-churn levels
+    ranked_signal = RANK(raw_signal)
+    return DECAYLINEAR(ranked_signal, 10)
```

