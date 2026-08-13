# Фактор `0cdffd80` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate abnormal volume: current volume relative to 60-day trend
    # This captures sudden institutional flow shocks rather than absolute scale
    v_ema = EMA(v, 60)
    abnormal_v = v / v_ema.replace(0.0, np.nan)
    
    # Calculate 12-day price channel normalization to bound inputs
    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 12)) / rng
    
    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
    # 6-day window to remain responsive to short-term microstructure shifts
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
    
    # Apply EMA decay to the resulting cross-sectional ranks
    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
    # EMA is used to give more weight to recent days while preserving history
    final_factor = EMA(raw_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9849 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1010 | она же до штрафа за оборот |
| `rank_ic` | +0.0110 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6623 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1167 | RankICIR на окне допуска |
| `sharpe_val` | +0.4414 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6520 | Calmar там же |
| `mdd_val` | +0.3480 | максимальная просадка там же |
| `b2_sharpe` | -0.3385 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0453 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0002 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.4280 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9740 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3b654bd`; explore=`55e4bfdf`; inspirations=`c1e1f625`, `a8c7b0de`

## Why this mutation
This model blends the price-volume interplay mechanism from Parent 2 with a stability-inducing trend following mechanism suggested by the insights. We replace raw volume with abnormal volume to capture institutional flow shocks and smooth the signal using decay to reduce the high turnover cost identified in Parent 2.

## Insights used
- Introduce intraday microstructure features like VWAP vs Close deviations or high-low range volatility (Parkinson) to replace simple price-change signals, aiming to lower style_max_corr and improve RankIC.
- Replace raw volume rank with 'abnormal volume' (volume / EMA(volume, 60)) to capture institutional flow shocks rather than just size ranking.
- The high turnover (signal_turnover_ann=64.5) penalizes fitness unnecessarily. Incorporate a time-series decay (e.g., EMA) on the factor ranking to smooth transitions and reduce turnover regularization costs.

## Concrete changes from the parent
1. **Replaced raw volume ranking with abnormal volume ratio (volume / 60-day EMA) to capture institutional liquidity shocks.** — Raw volume is biased by firm size and creates style crowding; scaling by a longer-term moving average identifies relative surges in activity which often correlate with alpha dissemination.
2. **Incorporated a 20-day EMA decay on the cross-sectional ranking to improve signal persistence.** — High turnover metrics in previous generations suggest the signal is too noisy; applying an exponential moving average to the final rank matrix stabilizes the holdings and reduces the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0cdffd80` | 2 | evolved | +0.9849 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a3b654bd` | 1 | seed | +1.4113 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a3b654bd.py
+++ child/0cdffd80.py
@@ -1,11 +1,31 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Extract panel data
     c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    h = panel["high"].unstack("secid")
+    lo = panel["low"].unstack("secid")
+    v = panel["volume"].unstack("secid")
+    
+    # Calculate abnormal volume: current volume relative to 60-day trend
+    # This captures sudden institutional flow shocks rather than absolute scale
+    v_ema = EMA(v, 60)
+    abnormal_v = v / v_ema.replace(0.0, np.nan)
+    
+    # Calculate 12-day price channel normalization to bound inputs
+    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
+    pos = (c - TS_MIN(lo, 12)) / rng
+    
+    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
+    # 6-day window to remain responsive to short-term microstructure shifts
+    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
+    
+    # Apply EMA decay to the resulting cross-sectional ranks
+    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
+    # EMA is used to give more weight to recent days while preserving history
+    final_factor = EMA(raw_signal, 20)
+    
+    return final_factor
```

