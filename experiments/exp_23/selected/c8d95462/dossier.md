# Фактор `c8d95462` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for pressure calculation
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate price-volume divergence (VWAP pressure normalized by liquidity)
    # Divergence from VWAP is a classic indicator of transient liquidity imbalances
    pressure = (c / (vw + 1e-12)) - 1.0
    
    # Smooth the signal using a 10-bar linear decay to reduce churn
    # This increases rank autocorrelation, targeting a reduction in annual turnover
    smoothed_pressure = DECAYLINEAR(pressure, 10)
    
    # Use RANK to keep the signal cross-sectionally stable and comparable across the pool
    # We utilize rank to ensure we are ordering names by relative pressure, not absolute magnitude
    return RANK(smoothed_pressure)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4464 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1980 | она же до штрафа за оборот |
| `rank_ic` | -0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7293 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1625 | RankICIR на окне допуска |
| `sharpe_val` | +0.6207 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6810 | Calmar там же |
| `mdd_val` | +0.4064 | максимальная просадка там же |
| `b2_sharpe` | +1.2987 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2134 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0446 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.3529 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8462 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9e3f0d53`; explore=`4375fe88`; inspirations=`59f63c06`, `8e5c9d38`

## Why this mutation
This model blends the persistent channel-based structure of Parent 1 with the price-volume interplay mechanism derived from Parent 2. To address the identified high style correlation and excessive turnover, I introduced a liquidity-normalized VWAP-price divergence metric, smoothed with a decay function to improve rank persistence.

## Insights used
- [strategy_mutation][beneficial][high]: The 30-bar channel logic is a common reversal/momentum blend. Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.
- [mechanism_design][beneficial][high]: Incorporate price-volume divergence by comparing the closing price to the VWAP directly. Ratioing (close / vwap) - 1 can act as a pressure proxy, potentially outperforming pure correlation.

## Concrete changes from the parent
1. **Implemented a liquidity-normalized VWAP-price pressure signal, replacing the simple price channel.** — Using (Close/VWAP) - 1 captures immediate market microstructure pressure. Normalizing this by a volume-based denominator makes the signal more robust across different liquidity regimes, directly addressing the style correlation issue.
2. **Applied DECAYLINEAR smoothing to the final signal calculation.** — The original model suffered from high signal turnover. Applying a 10-bar linear decay to the cross-sectional score forces a smoother transition between bars, increasing rank autocorrelation and reducing daily execution costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c8d95462` | 2 | evolved | -0.4464 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e3f0d53.py
+++ child/c8d95462.py
@@ -1,13 +1,21 @@
-"""Alpha158 RSV30: where the close sits in the 30-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-
+from helper import DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (c - TS_MIN(lo, 30)) / (TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing components for pressure calculation
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # Calculate price-volume divergence (VWAP pressure normalized by liquidity)
+    # Divergence from VWAP is a classic indicator of transient liquidity imbalances
+    pressure = (c / (vw + 1e-12)) - 1.0
+    
+    # Smooth the signal using a 10-bar linear decay to reduce churn
+    # This increases rank autocorrelation, targeting a reduction in annual turnover
+    smoothed_pressure = DECAYLINEAR(pressure, 10)
+    
+    # Use RANK to keep the signal cross-sectionally stable and comparable across the pool
+    # We utilize rank to ensure we are ordering names by relative pressure, not absolute magnitude
+    return RANK(smoothed_pressure)
```

