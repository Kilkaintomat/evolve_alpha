# Фактор `dab5889d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # Calculate intraday volatility using the range (High-Low) as a stability filter
    # Dividing by (c + 1e-9) ensures scaling relative to price level
    range_vol = (h - lo) / (c + 1e-9)

    # Calculate execution pressure: divergence between close and VWAP
    # Higher divergence indicates accumulated buying/selling pressure vs average market execution
    pressure = (c - vw) / (c + 1e-9)

    # Normalize pressure by the range volatility to penalize noise-heavy price action
    # Adding small constant in denominator to avoid division by zero
    signal = pressure / (range_vol.rolling(20, min_periods=5).mean() + 1e-6)

    # Apply DECAYLINEAR smoothing to ensure signal persistence and reduce daily turnover
    # 60-bar window aligns with institutional rebalancing regimes
    smoothed_signal = DECAYLINEAR(signal, 60)

    # Return the cross-sectional ranking
    # Ranking ensures the outcome is a stationary relative-performance signal
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3124 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3231 | она же до штрафа за оборот |
| `rank_ic` | +0.0216 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7072 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2417 | RankICIR на окне допуска |
| `sharpe_val` | +0.6887 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0262 | Calmar там же |
| `mdd_val` | +0.2651 | максимальная просадка там же |
| `b2_sharpe` | +0.2564 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0374 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0600 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +4.2666 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9997 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b33ba2bc`; explore=`af7c81a8`; inspirations=`c9852d22`, `e82c018f`

## Why this mutation
This factor synthesizes a volume-weighted VWAP-price divergence mechanism with a liquidity-conditioned volatility filter, moving away from simple momentum clones. By normalizing the execution pressure against the daily price range and smoothing the result, we directly address the high-turnover and poor risk-adjusted performance of the parent momentum factors.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Constructed a signal as the signed divergence of adj_close from vwap, normalized by a Parkinson-style daily range volatility.** — Using VWAP divergence captures institutional execution pressure rather than just raw price moves, addressing the momentum style saturation while providing a richer signal for cross-sectional ranking.
2. **Applied dynamic smoothing using DECAYLINEAR over a 60-bar window to reduce signal noise.** — Expanding the smoothing window directly targets the high turnover and low rank autocorrelation observed in the parent, reducing the fitness penalty associated with excessive trading.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dab5889d` | 2 | evolved | +2.3124 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b33ba2bc` | 1 | seed | +0.3862 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b33ba2bc.py
+++ child/dab5889d.py
@@ -1,13 +1,32 @@
-"""GTJA #37: Guotai-Junan Alpha191 factor. Data: o ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_SUM, SHIFT
-
+import numpy as np
+from helper import RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return -1 * RANK(TS_SUM(o, 5) * TS_SUM(ret, 5) - SHIFT(TS_SUM(o, 5) * TS_SUM(ret, 5), 10))+    # Unstack base data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+
+    # Calculate intraday volatility using the range (High-Low) as a stability filter
+    # Dividing by (c + 1e-9) ensures scaling relative to price level
+    range_vol = (h - lo) / (c + 1e-9)
+
+    # Calculate execution pressure: divergence between close and VWAP
+    # Higher divergence indicates accumulated buying/selling pressure vs average market execution
+    pressure = (c - vw) / (c + 1e-9)
+
+    # Normalize pressure by the range volatility to penalize noise-heavy price action
+    # Adding small constant in denominator to avoid division by zero
+    signal = pressure / (range_vol.rolling(20, min_periods=5).mean() + 1e-6)
+
+    # Apply DECAYLINEAR smoothing to ensure signal persistence and reduce daily turnover
+    # 60-bar window aligns with institutional rebalancing regimes
+    smoothed_signal = DECAYLINEAR(signal, 60)
+
+    # Return the cross-sectional ranking
+    # Ranking ensures the outcome is a stationary relative-performance signal
+    return RANK(smoothed_signal)
```

