# Фактор `23ee227e` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Calculate volume-weighted price trend using a 60-day DECAYLINEAR window.
    # This smooths the signal and reduces turnover compared to raw 20-day shifts.
    price_diff = c - SHIFT(c, 20)
    volume_trend = DECAYLINEAR(v * price_diff, 60)

    # Parkinson range volatility as a proxy for microstructure dynamics.
    # Scaling by turnover captures the liquidity premium in vol-of-vol.
    range_vol = ((h - l) / c)**2
    micro_vol = DECAYLINEAR(range_vol * v, 60)

    # Combine signals: volume-weighted trend minus liquidity-scaled range vol.
    # This combination tilts toward names with strong trends but low liquidity-adjusted volatility.
    combined = volume_trend / (micro_vol + 1e-9)

    # Rank across cross-section to standardize and stabilize signals.
    # Rank is robust to outliers and cross-sectional skewness.
    return RANK(combined)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8999 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.8636 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0945 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2044 | RankICIR на окне допуска |
| `sharpe_val` | +0.6728 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9352 | Calmar там же |
| `mdd_val` | +0.2927 | максимальная просадка там же |
| `b2_sharpe` | +1.9377 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2767 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0812 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.5048 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9909 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9843 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3a2d0cf8`; explore=`79e71138`; inspirations=`deddb5cc`, `29f24b2b`

## Why this mutation
The previous mechanism suffered from high turnover due to short horizons and linear noise-sensitive scaling. I have introduced a smoother, decay-based signal with a dynamic volatility-scaled volume-interplay mechanism, aiming to dampen rank churn and improve the information horizon.

## Insights used
- [strategy_mutation][harmful][high]: Current IMAX60 factor is highly persistent (autocorr 0.944), causing high turnover-related cost regularizer (0.085 subtracted). Reduce persistent signal bias by introducing faster-moving components or mean-reversion logic.
- [turnover_optimization][rigid][high]: Factor autocorrelation (0.789) is too low, causing high turnover (118.9) and regularizer penalties (0.297). Use DECAYLINEAR or longer EMA windows to stabilize rankings and reduce execution costs.
- [mechanism_design][beneficial][medium]: Intraday component (c-o)/o is weak. Replace with micro-structure metrics like Parkinson range (high/low) or Amihud illiquidity to capture volatility-based risk premia.

## Concrete changes from the parent
1. **Replaced high-frequency ZSCORE-based momentum with a DECAYLINEAR-smoothed volume-interplay signal.** — Using DECAYLINEAR (60-day) provides a more stable, time-weighted signal than simple ZSCORE, reducing the high signal turnover observed in previous iterations while maintaining responsiveness to recent volume-price patterns.
2. **Integrated a liquidity-weighted Parkinson range volatility measure.** — Replacing simple intraday returns with a volume-scaled Parkinson range (high/low) better captures microstructure risk and volatility premia, which aligns with the goal of improving selection PnL by focusing on less crowded, liquidity-sensitive signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `23ee227e` | 3 | evolved | -0.8999 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a2d0cf8` | 1 | seed | -1.4250 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a2d0cf8.py
+++ child/23ee227e.py
@@ -1,11 +1,28 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import SHIFT, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking input data for cross-sectional operations.
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+
+    # Calculate volume-weighted price trend using a 60-day DECAYLINEAR window.
+    # This smooths the signal and reduces turnover compared to raw 20-day shifts.
+    price_diff = c - SHIFT(c, 20)
+    volume_trend = DECAYLINEAR(v * price_diff, 60)
+
+    # Parkinson range volatility as a proxy for microstructure dynamics.
+    # Scaling by turnover captures the liquidity premium in vol-of-vol.
+    range_vol = ((h - l) / c)**2
+    micro_vol = DECAYLINEAR(range_vol * v, 60)
+
+    # Combine signals: volume-weighted trend minus liquidity-scaled range vol.
+    # This combination tilts toward names with strong trends but low liquidity-adjusted volatility.
+    combined = volume_trend / (micro_vol + 1e-9)
+
+    # Rank across cross-section to standardize and stabilize signals.
+    # Rank is robust to outliers and cross-sectional skewness.
+    return RANK(combined)
```

