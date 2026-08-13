# Фактор `d8a795f6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Price-Channel Position: (c - min) / (max - min) over 20 days
    # Using 20-day window to capture slightly slower momentum trends than the parent.
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng

    # 2. Abnormal Volume: volume relative to its 60-day EMA
    # Captures flow shocks (institutional activity) vs absolute volume rank.
    vol_ema = EMA(v, 60)
    abnormal_vol = v / (vol_ema + 1e-9)

    # 3. Microstructure Momentum: Correlation of position and abnormal volume
    # Using 20-day correlation to stabilize the signal and reduce turnover.
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_vol), 20)

    # 4. Smoothing and Cross-sectional Enforcement
    # Applying linear decay to weight recent signals more while maintaining stability.
    # ZSCORE enforces strong cross-sectional ordering to improve RankIC.
    smoothed = DECAYLINEAR(raw_signal, 20)
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5870 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6498 | она же до штрафа за оборот |
| `rank_ic` | +0.0065 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5085 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1128 | RankICIR на окне допуска |
| `sharpe_val` | +0.0966 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3474 | Calmar там же |
| `mdd_val` | +0.4080 | максимальная просадка там же |
| `b2_sharpe` | -0.6752 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0860 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0109 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.1064 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9908 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`55e4bfdf`; explore=`ea34bd0e`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
I am combining the structure of the high-fitness price-volume correlation mechanism with an adaptive turnover-regularized smoothing approach. By replacing raw rank-based volume with an 'abnormal volume' shock and introducing a cross-sectional ZSCORE, I aim to improve directionality and reduce the high turnover penalty observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]: The factor exhibits high turnover (145.8) leading to a significant penalty. Increase the windows (e.g., to 20-40) or add DECAYLINEAR to smooth signals and lower turnover, improving fitness.
- [strategy_mutation][beneficial][high]: Negative b2_net_pnl suggests the alpha is noisy. Replace the raw volume rank with 'abnormal volume' (volume / EMA(volume, 60)) to capture institutional flow shocks rather than just size ranking.
- [policy_bias][harmful][high]: RankIC is low (0.0025). The signal currently lacks strong cross-sectional directionality. Add a cross-sectional RANK or ZSCORE to the final output to enforce better dispersion across the 50-stock universe.

## Concrete changes from the parent
1. **Replaced the raw volume rank mechanism with a localized 'abnormal volume' shock derived from the ratio of volume to its 60-day EMA.** — Institutional volume shocks often precede significant price moves; by normalizing current volume against a long-term moving average, we capture 'abnormal' flow rather than noise, which should improve the signal's information content (RankIC).
2. **Introduced a cross-sectional ZSCORE to the final output signal and increased the correlation lookback window.** — The ZSCORE ensures the factor maintains a standard cross-sectional dispersion, addressing low RankIC and improving the signal's ability to rank names effectively across the 50-stock universe.
3. **Increased the smoothing lookback from 6 to 20 bars and applied DECAYLINEAR for signal stabilization.** — High turnover is the primary fitness killer. Increasing the smoothing horizon reduces the sensitivity to daily noise, thereby decreasing trading frequency and turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d8a795f6` | 3 | evolved | +0.5870 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/55e4bfdf.py
+++ child/d8a795f6.py
@@ -1,21 +1,31 @@
-"""Alpha#55 (Kakushadze 2016): (-1 * correlation(rank(((close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12)))), rank(volume), 6)).
-
-Data: close, high, low, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR
-
+from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)  # 12-дн. диапазон (защита от 0)
-    pos = (c - TS_MIN(lo, 12)) / rng
-    return -1.0 * TS_CORR(RANK(pos), RANK(v), 6)  # минус корреляция позиции в 12-дн. канале и ранга объёма+    # Raw data extraction
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+
+    # 1. Price-Channel Position: (c - min) / (max - min) over 20 days
+    # Using 20-day window to capture slightly slower momentum trends than the parent.
+    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
+    pos = (c - TS_MIN(lo, 20)) / rng
+
+    # 2. Abnormal Volume: volume relative to its 60-day EMA
+    # Captures flow shocks (institutional activity) vs absolute volume rank.
+    vol_ema = EMA(v, 60)
+    abnormal_vol = v / (vol_ema + 1e-9)
+
+    # 3. Microstructure Momentum: Correlation of position and abnormal volume
+    # Using 20-day correlation to stabilize the signal and reduce turnover.
+    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_vol), 20)
+
+    # 4. Smoothing and Cross-sectional Enforcement
+    # Applying linear decay to weight recent signals more while maintaining stability.
+    # ZSCORE enforces strong cross-sectional ordering to improve RankIC.
+    smoothed = DECAYLINEAR(raw_signal, 20)
+    return ZSCORE(smoothed)
```

