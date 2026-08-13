# Фактор `2550512d` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume fields, unstacking to (begin, secid)
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # VWAP pressure: how far price deviates from volume-weighted average
    # Represents liquidity-based divergence that momentum models often ignore
    vwap_pressure = (close - vwap) / close
    
    # Trend component: 40-bar trend to capture medium-term dynamics
    # SLOPE_T is more robust than simple return for trend direction
    trend = SLOPE_T(close, 40)
    
    # Combine trend and pressure with a turnover-based dampener
    # This forces the signal to be more reactive when turnover is low
    # and stabilizes it when participation is high
    raw_signal = (trend * 0.7) + (vwap_pressure * 0.3)
    smoothed_signal = EMA(raw_signal, 20)
    
    # Apply turnover scaling to penalize erratic signals in illiquid names
    # Using ZSCORE ensures the factor is cross-sectionally stable
    final_factor = ZSCORE(smoothed_signal / (EMA(turnover, 20) + 1e-6))
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6159 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6587 | она же до штрафа за оборот |
| `rank_ic` | +0.0133 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8387 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1916 | RankICIR на окне допуска |
| `sharpe_val` | +0.5138 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6970 | Calmar там же |
| `mdd_val` | +0.3406 | максимальная просадка там же |
| `b2_sharpe` | +1.3432 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1775 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0772 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.1172 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9883 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`55476013`; explore=`9541a28e`; inspirations=`ac2d905b`, `8eeb46bf`

## Why this mutation
This factor combines a price-trend mechanism with volume-weighted liquidity dynamics to move away from pure momentum clones. By incorporating a VWAP-based pressure metric (relative vs. Close) and dampening it with a turnover-scaled denominator, it targets both signal quality and churn reduction.

## Insights used
- mechanism_expansion
- turnover_tuning
- matrix_reinitialization

## Concrete changes from the parent
1. **Integrated VWAP-Close pressure with a turnover-ratio scaling factor.** — Moving from pure price-slope to volume-informed mechanisms reduces style-correlation with momentum clones and adds microstructure sensitivity. Scaling by turnover helps normalize signal impact in liquid vs. illiquid names.
2. **Replaced static lookback windows with exponentially weighted averages.** — Smoothing the inputs reduces high-frequency noise and improves the consistency of the signal, addressing the negative martin_recency observed in high-churn factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2550512d` | 2 | evolved | +0.6159 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/55476013.py
+++ child/2550512d.py
@@ -1,11 +1,30 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
+from helper import ZSCORE, EMA
 from seed_pools.ops import SLOPE_T
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extracting necessary price and volume fields, unstacking to (begin, secid)
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # VWAP pressure: how far price deviates from volume-weighted average
+    # Represents liquidity-based divergence that momentum models often ignore
+    vwap_pressure = (close - vwap) / close
+    
+    # Trend component: 40-bar trend to capture medium-term dynamics
+    # SLOPE_T is more robust than simple return for trend direction
+    trend = SLOPE_T(close, 40)
+    
+    # Combine trend and pressure with a turnover-based dampener
+    # This forces the signal to be more reactive when turnover is low
+    # and stabilizes it when participation is high
+    raw_signal = (trend * 0.7) + (vwap_pressure * 0.3)
+    smoothed_signal = EMA(raw_signal, 20)
+    
+    # Apply turnover scaling to penalize erratic signals in illiquid names
+    # Using ZSCORE ensures the factor is cross-sectionally stable
+    final_factor = ZSCORE(smoothed_signal / (EMA(turnover, 20) + 1e-6))
+    
+    return final_factor
```

