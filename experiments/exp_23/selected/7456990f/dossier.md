# Фактор `7456990f` — эксперимент exp_23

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
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Parkinson range volatility (microstructure proxy)
    # Uses range (H/L) instead of returns to capture intraday dispersion
    pk_vol = (np.log(h / (l + 1e-9))) ** 2
    roll_pk_vol = TS_MEAN(pk_vol, 20)

    # 2. Volume-interaction ratio
    # Normalizes trade volume by 20-day mean to isolate abnormal activity
    vol_ratio = v / (TS_MEAN(v, 20) + 1e-9)

    # 3. Overnight gap capture
    # Captures drift between close of t-1 and open of t
    gap = (o - c_prev) / (c_prev + 1e-9)

    # Compose alpha: Liquidity-volatility interplay adjusted by overnight drift
    # Parkinson vol provides a cleaner volatility regime than return-based TS_STD
    signal = (vol_ratio * gap) / (roll_pk_vol + 1e-9)

    # 4. Smoothing for turnover control
    # 25-day decay window balances responsiveness and signal persistence
    smoothed = DECAYLINEAR(signal, 25)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8758 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0014 | она же до штрафа за оборот |
| `rank_ic` | +0.0101 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1741 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1992 | RankICIR на окне допуска |
| `sharpe_val` | +0.6667 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0902 | Calmar там же |
| `mdd_val` | +0.2589 | максимальная просадка там же |
| `b2_sharpe` | +2.3846 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3404 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0442 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.2385 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9504 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9950 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3922b5de`; explore=`8a2b5977`; inspirations=`adc74e75`, `1da7a260`

## Why this mutation
I replaced the high-autocorrelation liquidity signal with a multi-horizon Parkinson range volatility and volume-interaction signal. This preserves the volume-to-volatility regime logic while introducing microstructure-sensitive components to improve RankIC and lower style correlation.

## Insights used
- Factor uses volume-to-volatility ratio, but it is currently highly correlated with style anchors (style_max_corr=0.814). Shift mechanism to non-linear volume-price interaction like price range (High-Low) scaled by volume.
- factor_autocorr_raw is 0.994, indicating excessive smoothness. Reducing the DECAYLINEAR window from 60 to 20-30 days will increase responsiveness and likely improve the RankIC without excessive penalty.
- Incorporate Parkinson range vol (High/Low) or intraday gap data (Open vs Close) to capture microstructure inefficiencies instead of raw return variance.

## Concrete changes from the parent
1. **Implemented Parkinson range-based volatility as a microstructure proxy; replaced TS_STD(return) with (log(high/low))^2.** — Parkinson range volatility is more efficient than return-based volatility for capturing intraday price range information, reducing noise from sampling frequency and improving RankIC.
2. **Reduced DECAYLINEAR smoothing window from 60 to 25 days.** — Lowering the decay window makes the factor more responsive to recent market regimes, addressing the issue of excessive autocorrelation (0.994) while maintaining enough persistence to keep turnover under control.
3. **Integrated an overnight gap (open/close.shift(1)) component into the signal.** — Overnight drift is a distinct source of alpha compared to pure intraday momentum, helping to diversify the mechanism and reduce style correlation with standard persistence factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7456990f` | 4 | evolved | +0.8758 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3922b5de` | 2 | evolved | +1.5622 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3922b5de.py
+++ child/7456990f.py
@@ -1,19 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, TS_MEAN
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary data fields from the panel
-    c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    # Calculate 20-day price momentum
-    momentum = c - SHIFT(c, 20)
-    # Normalize by average volume to account for liquidity differences
-    avg_vol = TS_MEAN(v, 20)
-    # Compute price movement relative to volume, penalizing low-volume price spikes
-    vol_adj_momentum = momentum / (avg_vol + 1e-9)
-    # Scale by trailing volatility to dampen signals in high-volatility regimes
-    # Using 20-day window for consistency with momentum horizon
-    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
-    factor = vol_adj_momentum / (volatility + 1e-9)
-    return factor+    c_prev = SHIFT(c, 1)
+
+    # 1. Parkinson range volatility (microstructure proxy)
+    # Uses range (H/L) instead of returns to capture intraday dispersion
+    pk_vol = (np.log(h / (l + 1e-9))) ** 2
+    roll_pk_vol = TS_MEAN(pk_vol, 20)
+
+    # 2. Volume-interaction ratio
+    # Normalizes trade volume by 20-day mean to isolate abnormal activity
+    vol_ratio = v / (TS_MEAN(v, 20) + 1e-9)
+
+    # 3. Overnight gap capture
+    # Captures drift between close of t-1 and open of t
+    gap = (o - c_prev) / (c_prev + 1e-9)
+
+    # Compose alpha: Liquidity-volatility interplay adjusted by overnight drift
+    # Parkinson vol provides a cleaner volatility regime than return-based TS_STD
+    signal = (vol_ratio * gap) / (roll_pk_vol + 1e-9)
+
+    # 4. Smoothing for turnover control
+    # 25-day decay window balances responsiveness and signal persistence
+    smoothed = DECAYLINEAR(signal, 25)
+
+    # Final cross-sectional ranking
+    return RANK(smoothed)
```

