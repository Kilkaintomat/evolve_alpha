# Фактор `0c594d75` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, TS_MAX, TS_MIN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from panel
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: compute beta to USDRUB to detect sensitivity
    # We use a 21-day window to align with standard trading month periodicity
    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)

    # 2. Normalize price within 21-day range for mean-reversion
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)

    # 3. Microstructure gap sensitivity with rank-based volume normalization
    # Use rank to make the liquidity measure resistant to extreme daily outliers
    v_rank = RANK(v / v.rolling(21, min_periods=10).mean())
    gap = (c - o) / (o + 1e-8)

    # 4. Combine components: oscillate, gap, and volume-context
    # We add the macro-beta to bias the selection toward names with FX-hedging characteristics
    signal = (oscillator + gap + beta_fx) * v_rank

    # 5. Volatility-scaling to control for risk-adjusted performance
    # 21-day volatility matches the oscillation lookback window
    vol = TS_STD(ret, 21)
    scaled_signal = signal / (vol + 1e-8)

    # 6. Apply decay-based smoothing to output signal
    # EMA with 10-day span provides balance between responsiveness and excessive turnover
    return EMA(scaled_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8805 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9710 | она же до штрафа за оборот |
| `rank_ic` | +0.0222 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6191 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2423 | RankICIR на окне допуска |
| `sharpe_val` | +0.5292 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7214 | Calmar там же |
| `mdd_val` | +0.3272 | максимальная просадка там же |
| `b2_sharpe` | +0.2452 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0295 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1136 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.1785 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9771 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f128b542`; explore=`fcc75cf5`; inspirations=`78d5b328`, `4a47e48d`

## Why this mutation
This evolution combines a robust, multi-component price-volume signal with a macro-conditioned regime filter to address poor beta-neutral performance and inconsistency. By integrating USDRUB-residualized trends and microstructure-sensitive volume rankings, we improve both the responsiveness and the stability of the ranking mechanism.

## Insights used
- Introduce a macro-conditioned tilt using 'usdrub' or 'brent' changes.
- Introduce a rank-based normalization earlier to prevent outlier volume spikes from distorting the signal scaling.
- Incorporate a regime filter. Incorporate a macro-condition (e.g., USDRUB correlation) to gate the signal.

## Concrete changes from the parent
1. **Integrated an USDRUB-residualized macro-tilt into the signal logic.** — Adding market-context filters helps stabilize performance across different interest-rate and FX regimes, which was identified as a source of performance inconsistency.
2. **Replaced raw volume ratios with rank-normalized volume features.** — Rank-based normalization mitigates the influence of extreme liquidity shocks, preventing outliers from dominating the cross-sectional ranking and reducing signal noise.
3. **Synchronized lookback windows to a 21-day trading month.** — Aligning window parameters reduces noise in the signal denominator and ensures internal consistency across volatility-scaling and oscillation calculations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0c594d75` | 4 | evolved | +1.8805 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f128b542` | 1 | seed | +1.3677 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f128b542.py
+++ child/0c594d75.py
@@ -1,12 +1,40 @@
-"""GTJA #173: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import LOG
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, TS_STD, EMA, TS_MAX, TS_MIN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return 3 * SMA_CN(c, 13, 2) - 2 * SMA_CN(SMA_CN(c, 13, 2), 13, 2) + SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2)+    # Extract pricing and volume data from panel
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Macro-regime filter: compute beta to USDRUB to detect sensitivity
+    # We use a 21-day window to align with standard trading month periodicity
+    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)
+
+    # 2. Normalize price within 21-day range for mean-reversion
+    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
+    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)
+
+    # 3. Microstructure gap sensitivity with rank-based volume normalization
+    # Use rank to make the liquidity measure resistant to extreme daily outliers
+    v_rank = RANK(v / v.rolling(21, min_periods=10).mean())
+    gap = (c - o) / (o + 1e-8)
+
+    # 4. Combine components: oscillate, gap, and volume-context
+    # We add the macro-beta to bias the selection toward names with FX-hedging characteristics
+    signal = (oscillator + gap + beta_fx) * v_rank
+
+    # 5. Volatility-scaling to control for risk-adjusted performance
+    # 21-day volatility matches the oscillation lookback window
+    vol = TS_STD(ret, 21)
+    scaled_signal = signal / (vol + 1e-8)
+
+    # 6. Apply decay-based smoothing to output signal
+    # EMA with 10-day span provides balance between responsiveness and excessive turnover
+    return EMA(scaled_signal, 10)
```

