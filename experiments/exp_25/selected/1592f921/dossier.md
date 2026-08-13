# Фактор `1592f921` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates a volume-weighted, volatility-scaled microstructure signal.
    The signal identifies stocks with persistent intraday price pressure (Close/VWAP) 
    relative to their typical liquidity, scaled by realized volatility to prioritize 
    stable alpha opportunities.
    """
    # Access daily data; unstack to cross-sectional frame
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # Measure price pressure: relative deviation of Close from VWAP
    # Positive: buying pressure; Negative: selling pressure
    pressure = (c / v) - 1.0

    # Scale by relative turnover to ensure we prioritize liquid names
    # and filter for high-conviction price moves
    scaled_pressure = pressure * t

    # Normalize by trailing 20-bar standard deviation to dampen
    # signal during high-volatility regimes where RankIC becomes unstable
    vol_norm = scaled_pressure / (TS_STD(r, 20) + 1e-9)

    # Use 60-bar EMA to align with the estimated information decay horizon
    # (40 bars) while significantly reducing rank churn compared to 20-bar EMA
    smoothed_signal = EMA(vol_norm, 60)

    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2109 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.1250 | она же до штрафа за оборот |
| `rank_ic` | +0.0110 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7959 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1260 | RankICIR на окне допуска |
| `sharpe_val` | +0.6778 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8072 | Calmar там же |
| `mdd_val` | +0.3629 | максимальная просадка там же |
| `b2_sharpe` | +1.1200 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1852 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0739 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.3522 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9592 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`3a2d0cf8`; explore=`1d320a8d`; inspirations=`deddb5cc`, `73af7c4d`

## Why this mutation
I am combining the high-conviction intraday microstructure insight (VWAP pressure) with a structural volatility-scaling term to reduce rank-flipping and dampen signal sensitivity during unstable market regimes. This hybrid approach specifically addresses the high churn (turnover penalty) and low volatility-adjusted performance noted in the lineage.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Volume-conditioned reversal factor with volatility scaling; specifically using (Close/VWAP-1) multiplied by relative turnover and normalized by 20-bar volatility.** — This change reduces signal noise and rank-flipping by dampening the signal during high-volatility periods while prioritizing high-conviction, high-liquidity trades, directly addressing the turnover cost and Sharpe issues observed in the lineage.
2. **Increased signal smoothing through a 60-bar EMA window; replacing the 20-bar EMA.** — The 60-bar window aligns the signal horizon more closely with the observed 40-bar decay horizon, reducing unnecessary rebalancing and lowering the annual turnover penalty (turnover_reg).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1592f921` | 3 | evolved | -3.2109 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a2d0cf8` | 1 | seed | -1.4250 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a2d0cf8.py
+++ child/1592f921.py
@@ -1,11 +1,35 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import RANK, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    """
+    Calculates a volume-weighted, volatility-scaled microstructure signal.
+    The signal identifies stocks with persistent intraday price pressure (Close/VWAP) 
+    relative to their typical liquidity, scaled by realized volatility to prioritize 
+    stable alpha opportunities.
+    """
+    # Access daily data; unstack to cross-sectional frame
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    t = panel['turnover'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+
+    # Measure price pressure: relative deviation of Close from VWAP
+    # Positive: buying pressure; Negative: selling pressure
+    pressure = (c / v) - 1.0
+
+    # Scale by relative turnover to ensure we prioritize liquid names
+    # and filter for high-conviction price moves
+    scaled_pressure = pressure * t
+
+    # Normalize by trailing 20-bar standard deviation to dampen
+    # signal during high-volatility regimes where RankIC becomes unstable
+    vol_norm = scaled_pressure / (TS_STD(r, 20) + 1e-9)
+
+    # Use 60-bar EMA to align with the estimated information decay horizon
+    # (40 bars) while significantly reducing rank churn compared to 20-bar EMA
+    smoothed_signal = EMA(vol_norm, 60)
+
+    # Final cross-sectional ranking to produce the alpha factor
+    return RANK(smoothed_signal)
```

