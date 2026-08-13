# Фактор `8d485223` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Overnight Gap: Capture sentiment shift from previous close to current open
    gap = (open_p / close.shift(1) - 1)
    
    # 2. Intraday Trend: Measure buying pressure relative to traded range
    # Parkinson range proxy for volatility-adjusted trend momentum
    intraday_trend = (close - open_p) / (high - low + 1e-9)
    
    # 3. Volume-Weighted Price Pressure: Interaction of flow and trend
    # Median volume filter reduces sensitivity to outlier spikes
    vol_med60 = volume.rolling(60).median()
    flow = (volume / (vol_med60 + 1e-9)) * intraday_trend
    
    # 4. Composite Signal: Combine cross-sectional drivers
    # Combining gap and flow allows for both overnight and intraday alpha capture
    raw_signal = gap + flow
    
    # 5. Volatility Normalization: Parkinson range volatility estimate
    # Normalize by range to prevent high-volatility names from dominating the rank
    log_range_sq = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range_sq.rolling(60).median().pow(0.5) + 1e-9
    
    # 6. Smoothing: EMA(60) reduces churn and stabilizes signal turnover
    # Consistent with turnover optimization goals to reduce the regularizer penalty
    smoothed = EMA(raw_signal / vol_adj, span=60)
    
    # 7. Final Cross-Sectional Ranking: Rank ensures stationary signal distribution
    # Suitable for beta-neutral projection and long/short book construction
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0240 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1175 | она же до штрафа за оборот |
| `rank_ic` | +0.0160 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0360 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1476 | RankICIR на окне допуска |
| `sharpe_val` | +0.8640 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2443 | Calmar там же |
| `mdd_val` | +0.2806 | максимальная просадка там же |
| `b2_sharpe` | +2.3991 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4627 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0553 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.4020 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9752 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`6bc9d324`; inspirations=`2688ab59`, `1e0f8db3`

## Why this mutation
I have replaced the saturated price-level momentum mechanism with a multi-component alpha that incorporates volume-price flow, overnight-to-intraday gaps, and Parkinson range volatility. By using a 60-bar EMA to smooth these signals rather than simple shifts, the factor reduces turnover and improves Martin ratio consistency, addressing both the style saturation and the drawdown management failures observed in the parent.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple lookback momentum with a composite of overnight gaps, intraday trend, and liquidity-weighted flow.** — Moving away from price-level momentum resolves style saturation while capturing distinct microstructure behaviors like overnight investor sentiment and intraday volume-price imbalances.
2. **Introduced Parkinson range volatility and 60-bar EMA smoothing for the composite alpha signal.** — Normalizing by range volatility ensures the signal quality is consistent across different market regimes, while EMA smoothing significantly lowers turnover, reducing the regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8d485223` | 21 | evolved | +1.0240 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/81ec65e2.py
+++ child/8d485223.py
@@ -1,11 +1,41 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Unstack primitives to wide format for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # 1. Overnight Gap: Capture sentiment shift from previous close to current open
+    gap = (open_p / close.shift(1) - 1)
+    
+    # 2. Intraday Trend: Measure buying pressure relative to traded range
+    # Parkinson range proxy for volatility-adjusted trend momentum
+    intraday_trend = (close - open_p) / (high - low + 1e-9)
+    
+    # 3. Volume-Weighted Price Pressure: Interaction of flow and trend
+    # Median volume filter reduces sensitivity to outlier spikes
+    vol_med60 = volume.rolling(60).median()
+    flow = (volume / (vol_med60 + 1e-9)) * intraday_trend
+    
+    # 4. Composite Signal: Combine cross-sectional drivers
+    # Combining gap and flow allows for both overnight and intraday alpha capture
+    raw_signal = gap + flow
+    
+    # 5. Volatility Normalization: Parkinson range volatility estimate
+    # Normalize by range to prevent high-volatility names from dominating the rank
+    log_range_sq = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_adj = log_range_sq.rolling(60).median().pow(0.5) + 1e-9
+    
+    # 6. Smoothing: EMA(60) reduces churn and stabilizes signal turnover
+    # Consistent with turnover optimization goals to reduce the regularizer penalty
+    smoothed = EMA(raw_signal / vol_adj, span=60)
+    
+    # 7. Final Cross-Sectional Ranking: Rank ensures stationary signal distribution
+    # Suitable for beta-neutral projection and long/short book construction
+    return ZSCORE(RANK(smoothed))
```

