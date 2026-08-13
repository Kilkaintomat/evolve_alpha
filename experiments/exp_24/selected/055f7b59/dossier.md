# Фактор `055f7b59` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Use a 20-day trend slope as a signal of local momentum
    trend = SLOPE_T(c, 20)
    
    # Incorporate daily turnover as a liquidity-based weighting factor
    # Dividing trend by turnover penalizes low-volume moves (likely noise)
    # and highlights strong institutional volume trends
    liq_flow = trend / (t + 1e-9)
    
    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
    # and significantly reduce turnover churn
    smoothed_signal = EMA(liq_flow, 15)
    
    # Standardize cross-sectionally to handle market-wide regimes
    # before final ranking calculation
    norm_signal = ZSCORE(smoothed_signal)
    
    # Return raw ranks to maximize ordinal information utility
    return RANK(norm_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9374 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0022 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0625 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2018 | RankICIR на окне допуска |
| `sharpe_val` | +0.7525 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1199 | Calmar там же |
| `mdd_val` | +0.2632 | максимальная просадка там же |
| `b2_sharpe` | +1.9075 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2673 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0639 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.9344 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9704 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`926bd9cd`; explore=`23b0995b`; inspirations=`6225a488`, `1c407a9a`

## Why this mutation
Integrate volume-price interaction and regime-adaptive smoothing to move away from saturated price-momentum families. By combining volume-based liquidity signals with a 20-day slope and EMA decay, we create a more stable, lower-turnover mechanism that exploits lead-lag dynamics.

## Insights used
- [mechanism_diversification][beneficial][medium]
- [new_mechanism][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Implemented a volume-price interplay mechanism using turnover and close-price trends.** — Moving from pure price-based momentum to volume-informed anomalies diversifies the style signature and reduces clone risk.
2. **Incorporated EMA(lambda=0.1) smoothing to increase signal decay horizon and reduce turnover.** — High churn erodes fitness via turnover regularizer; exponential smoothing stabilizes signals across low-liquidity regimes.
3. **Applied cross-sectional ZSCORE to normalize the signal before final ranking.** — Standardization ensures the factor is robust to outliers and cross-sectional scale variations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `055f7b59` | 2 | evolved | +1.9374 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/926bd9cd.py
+++ child/055f7b59.py
@@ -1,11 +1,27 @@
-"""Alpha158 RANK60: percentile of the current close within its trailing 60 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract basic market data
+    c = panel['close'].unstack('secid')
+    t = panel['turnover'].unstack('secid')
+    
+    # Use a 20-day trend slope as a signal of local momentum
+    trend = SLOPE_T(c, 20)
+    
+    # Incorporate daily turnover as a liquidity-based weighting factor
+    # Dividing trend by turnover penalizes low-volume moves (likely noise)
+    # and highlights strong institutional volume trends
+    liq_flow = trend / (t + 1e-9)
+    
+    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
+    # and significantly reduce turnover churn
+    smoothed_signal = EMA(liq_flow, 15)
+    
+    # Standardize cross-sectionally to handle market-wide regimes
+    # before final ranking calculation
+    norm_signal = ZSCORE(smoothed_signal)
+    
+    # Return raw ranks to maximize ordinal information utility
+    return RANK(norm_signal)
```

