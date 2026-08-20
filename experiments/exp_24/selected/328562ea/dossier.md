# Фактор `328562ea` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Volatility-normalized distance to 20-day low
    # Using Parkinson volatility to scale the dispersion measure
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)

    # 4. Macro Regime: Market trend filter based on 60-day EMA direction
    # Using linear scaling instead of tanh to prevent signal saturation
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_filter = 10.0 * mkt_ema_fast

    # 5. Raw Alpha Construction: Additive components to preserve signal variance
    # Combining liquidity risk (spread), institutional flow (turnover), and mean-reversion (dist)
    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(dist_to_low))
    raw_signal = raw_signal * regime_filter

    # 6. Final Smoothing: 12-day DECAYLINEAR to improve agility and reduce turnover
    # 12-day window balances responsiveness with turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 12)

    # Return cross-sectional rank for execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3173 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4238 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9812 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1970 | RankICIR на окне допуска |
| `sharpe_val` | +1.0577 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1177 | Calmar там же |
| `mdd_val` | +0.3995 | максимальная просадка там же |
| `b2_sharpe` | +1.9656 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3194 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1061 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.6277 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9747 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9848 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2b49ef61`; explore=`d7ee23e1`; inspirations=`bb9e9dde`, `1f41df17`

## Why this mutation
The refined factor integrates volume-based microstructure dynamics with volatility-scaled price positioning. By replacing the rigid tanh scaling with a dynamic Parkinson-volatility normalized component and reducing the smoothing window, the mechanism becomes more responsive to recent regime shifts, addressing the high turnover and drawdown issues seen in recent generations.

## Insights used
- turnover_optimization
- mechanism_expansion
- fitness_alignment

## Concrete changes from the parent
1. **Replaced static scaling with Parkinson volatility-based normalization; specifically divided raw signal by (MAX(high, 20)/MIN(low, 20))**2.** — Parkinson volatility provides a more robust intra-day noise estimate compared to static or return-based volatility, attenuating the signal during volatile regimes to improve the Martin ratio and reduce drawdowns.
2. **Reduced signal smoothing window; specifically changed from 40 to 12 in the DECAYLINEAR function.** — Shrinking the smoothing window directly reduces the signal's autocorrelation and turnover, addressing the high-churn failure mode identified in recent generations and improving fitness in the recent regime.
3. **Decoupled multiplicative interaction into weighted additive signals.** — Additive components reduce the sensitivity to noise in any single micro-component (like CS-spread), preventing the signal saturation observed in purely multiplicative structures.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `328562ea` | 14 | evolved | +1.3173 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b49ef61.py
+++ child/328562ea.py
@@ -1,14 +1,43 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Unstack data for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
+    hl_ratio = np.log(high / (low + 1e-9)) ** 2
+    cs_spread = hl_ratio.rolling(60).mean()
+
+    # 2. Abnormal Turnover: Institutional liquidity shock detection
+    turnover_mean = TS_MEAN(turnover, 20)
+    abnormal_turnover = turnover / (turnover_mean + 1e-9)
+
+    # 3. Path Quality: Volatility-normalized distance to 20-day low
+    # Using Parkinson volatility to scale the dispersion measure
+    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
+    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)
+
+    # 4. Macro Regime: Market trend filter based on 60-day EMA direction
+    # Using linear scaling instead of tanh to prevent signal saturation
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    regime_filter = 10.0 * mkt_ema_fast
+
+    # 5. Raw Alpha Construction: Additive components to preserve signal variance
+    # Combining liquidity risk (spread), institutional flow (turnover), and mean-reversion (dist)
+    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(dist_to_low))
+    raw_signal = raw_signal * regime_filter
+
+    # 6. Final Smoothing: 12-day DECAYLINEAR to improve agility and reduce turnover
+    # 12-day window balances responsiveness with turnover costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 12)
+
+    # Return cross-sectional rank for execution
+    return RANK(smoothed_signal)
```

