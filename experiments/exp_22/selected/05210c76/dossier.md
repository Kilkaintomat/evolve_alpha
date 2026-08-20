# Фактор `05210c76` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume data
    # Use adj_close to maintain consistency with dividend/split adjustments
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate 30-day price trend speed using SLOPE_T
    trend = SLOPE_T(c, 30)
    
    # Calculate relative volume (abnormal volume) to modulate conviction
    # Dividing by 60-day mean volume normalizes for varying liquidity per stock
    rel_vol = v / (TS_MEAN(v, 60) + 1e-6)
    
    # Modulate trend by relative volume
    # Stocks with high volume-backed price trends are prioritized
    conviction_trend = trend * rel_vol
    
    # Apply DECAYLINEAR to smooth the factor and improve signal persistence
    # A 20-bar horizon balances responsiveness with the need to reduce high-frequency churn
    return DECAYLINEAR(conviction_trend, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7170 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7693 | она же до штрафа за оборот |
| `rank_ic` | +0.0177 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9876 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1920 | RankICIR на окне допуска |
| `sharpe_val` | +0.6718 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9607 | Calmar там же |
| `mdd_val` | +0.2843 | максимальная просадка там же |
| `b2_sharpe` | +1.7502 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2552 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0777 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.9350 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9824 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`8fefb0b8`; explore=`2ab1da82`; inspirations=`d6dca84c`, `9e59c094`

## Why this mutation
I synthesized the robust trend-following structure of Parent 1 with the microstructure-aware liquidity weighting suggested by Inspiration 1 and the insights regarding turnover reduction. By replacing the raw price slope with a liquidity-adjusted volume-weighted trend and applying a smoothing decay, I expect to reduce style crowding while capturing price-volume interplay.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (SLOPE_T/close) is a high-correlation style clone
- [strategy_mutation][beneficial][high]: Introduce volume-based anomalies
- [threshold_tuning][fragile][medium]: Factor exhibits high autocorrelation (0.989) and slow decay (37.3)

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted price trend using the ratio of volume to its rolling mean as a conviction modulator.** — This replaces the simple price trend with a conviction-weighted signal, reducing noise and increasing sensitivity to volume-backed price movements, which is more robust than a raw price slope.
2. **Integrated DECAYLINEAR to smooth the factor output.** — High autocorrelation and slow decay in the original suggested a need for better signal persistence and noise reduction. Smoothing helps dampen erratic turnover while maintaining the structural information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05210c76` | 2 | evolved | +1.7170 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8fefb0b8.py
+++ child/05210c76.py
@@ -1,11 +1,24 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import SLOPE_T, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary price and volume data
+    # Use adj_close to maintain consistency with dividend/split adjustments
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # Calculate 30-day price trend speed using SLOPE_T
+    trend = SLOPE_T(c, 30)
+    
+    # Calculate relative volume (abnormal volume) to modulate conviction
+    # Dividing by 60-day mean volume normalizes for varying liquidity per stock
+    rel_vol = v / (TS_MEAN(v, 60) + 1e-6)
+    
+    # Modulate trend by relative volume
+    # Stocks with high volume-backed price trends are prioritized
+    conviction_trend = trend * rel_vol
+    
+    # Apply DECAYLINEAR to smooth the factor and improve signal persistence
+    # A 20-bar horizon balances responsiveness with the need to reduce high-frequency churn
+    return DECAYLINEAR(conviction_trend, 20)
```

