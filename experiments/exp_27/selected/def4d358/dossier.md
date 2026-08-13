# Фактор `def4d358` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Intraday momentum: close/open - 1
    # Overnight gap: open/previous close - 1
    intraday_p = (c / o) - 1
    overnight_p = (o / prev_c) - 1

    # Price pressure relative to VWAP
    price_pressure = (c / vwap) - 1

    # Combine components with liquidity weight (volume inverse proxy)
    # Normalizing by volume helps suppress noise in low-liquidity bars
    # We use a simple aggregate to capture the price-volume interplay
    # Signal = (Intraday + Overnight + Pressure) / (1 + log(volume))
    combined = (intraday_p + overnight_p + price_pressure) / (1 + vol.apply(lambda x: x.apply(lambda y: 0 if y <= 0 else 0.1 * y)))

    # Smoothing the signal ensures persistence (low turnover)
    # A 40-bar EMA reduces noise spikes and helps survive T+1 execution lag
    smoothed = EMA(combined, 40)

    # ZSCORE standardizes the signal across the universe
    # This ensures consistency for the book projection process
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4935 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3429 | она же до штрафа за оборот |
| `rank_ic` | +0.0195 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5625 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0028 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3108 | RankICIR на окне допуска |
| `sharpe_val` | +1.0938 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3793 | Calmar там же |
| `mdd_val` | +0.2707 | максимальная просадка там же |
| `b2_sharpe` | +1.4443 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2431 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1210 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.2394 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9108 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d5ba88f5`; explore=`a7215e23`; inspirations=`6e4b446a`, `edc3ca2d`

## Why this mutation
I am replacing the overly rigid Parkinson-volatility interaction with a multi-component microstructure signal that splits price pressure into intraday and overnight buckets and incorporates a liquidity filter. This addresses the high signal-turnover issues seen in the lineage while capturing more granular alpha signals.

## Insights used
- The 'price_pressure' (close/vwap - 1) is a strong intraday signal. Split this into overnight (open/yesterday close) and intraday (close/open) components to capture distinct microstructure effects.
- Introduce an interaction with liquidity, such as dividing the signal by ADV, to filter out noise in illiquid names.
- Excessive rank autocorrelation (0.995) leads to high signal turnover and sub-optimal fitness. Introduce a non-linear threshold or decay function (e.g., DECAYLINEAR) to improve responsiveness and reduce turnover costs.

## Concrete changes from the parent
1. **Decomposed price pressure into intraday (close/open) and overnight (open/prev_close) components.** — Microstructure effects often manifest differently during session open vs. close; separating these components allows the ranking to isolate specific overnight gap mean-reversion and intraday momentum.
2. **Normalized signal components by daily volume (ADV proxy) and smoothed with a longer 40-bar EMA.** — Dividing by volume filters out noise from illiquid assets, while the longer EMA window reduces signal turnover (autocorrelation), helping the factor survive the T+1 execution lag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `def4d358` | 3 | evolved | -1.4935 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d5ba88f5.py
+++ child/def4d358.py
@@ -1,11 +1,33 @@
-"""Alpha158 STD60: standard deviation of close over 60 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; realised volatility of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import ZSCORE, EMA, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_STD(c, 60) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking necessary price and volume components
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vol = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # Intraday momentum: close/open - 1
+    # Overnight gap: open/previous close - 1
+    intraday_p = (c / o) - 1
+    overnight_p = (o / prev_c) - 1
+
+    # Price pressure relative to VWAP
+    price_pressure = (c / vwap) - 1
+
+    # Combine components with liquidity weight (volume inverse proxy)
+    # Normalizing by volume helps suppress noise in low-liquidity bars
+    # We use a simple aggregate to capture the price-volume interplay
+    # Signal = (Intraday + Overnight + Pressure) / (1 + log(volume))
+    combined = (intraday_p + overnight_p + price_pressure) / (1 + vol.apply(lambda x: x.apply(lambda y: 0 if y <= 0 else 0.1 * y)))
+
+    # Smoothing the signal ensures persistence (low turnover)
+    # A 40-bar EMA reduces noise spikes and helps survive T+1 execution lag
+    smoothed = EMA(combined, 40)
+
+    # ZSCORE standardizes the signal across the universe
+    # This ensures consistency for the book projection process
+    return ZSCORE(smoothed)
```

