# Фактор `a3f09a09` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
    # Normalizing by high-low range to focus on information vs noise
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    range_vol = (h / l) - 1 + 1e-6
    raw_signal = (intraday_ret + overnight_ret) / range_vol

    # 2. Liquidity weighting: Identify abnormal volume shocks instead of pure size
    # Dividing turnover by its 20-day mean isolates momentum in liquidity flow
    turnover_ma = TS_MEAN(t, 20)
    liquidity_shock = t / (turnover_ma + 1e-9)
    weighted_signal = raw_signal * liquidity_shock

    # 3. Temporal smoothing to reduce churn while maintaining responsiveness
    # 30-bar DECAYLINEAR reduces excessive persistence from the 63-bar version
    smoothed = DECAYLINEAR(weighted_signal, 30)

    # 4. Rank and ZScore for cross-sectional stability
    # Ensures the signal is well-behaved for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0402 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9030 | она же до штрафа за оборот |
| `rank_ic` | +0.0157 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6217 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2178 | RankICIR на окне допуска |
| `sharpe_val` | +1.2201 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6429 | Calmar там же |
| `mdd_val` | +0.2725 | максимальная просадка там же |
| `b2_sharpe` | +3.4803 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6950 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0649 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.8817 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9573 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9940 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8865a0be`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `59ef498c`

## Why this mutation
The current mechanism is style-heavy (momentum-like) and suffers from high persistence; I am introducing a relative-turnover interaction to capture abnormal volume shocks and shortening the decay window to improve flexibility and reduce autocorrelation. This strategy combines the proven liquidity-weighting approach with a more dynamic, shock-based mechanism to diversify away from simple price momentum.

## Insights used
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][neutral][high]

## Concrete changes from the parent
1. **Replaced static liquidity weighting with a relative turnover shock measure (turnover / 20-day moving average).** — Static log-volume weighting biases the signal toward large caps regardless of current liquidity regimes. A relative turnover measure identifies abnormal volume spikes, which are more indicative of structural information flow, and should improve the factor's diversification away from raw momentum.
2. **Reduced the DECAYLINEAR window from 63 to 30 bars.** — High persistence (autocorr 0.968) suggests the factor is too slow to react to recent market microstructure changes. A 30-bar window provides a better balance between signal stability and responsiveness, helping to reduce autocorrelation and improve rank-ICIR in regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a3f09a09` | 9 | evolved | -1.0402 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8865a0be.py
+++ child/a3f09a09.py
@@ -1,43 +1,34 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SIGNEDPOWER, TS_MEAN, TS_STD
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for per-security processing
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstacking primitives for vector processing
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    t = panel['turnover'].unstack('secid')
+    prev_c = SHIFT(c, 1)
 
-    # 1. Microstructure: VWAP pressure
-    # Using log range for Parkinson volatility normalization
-    log_range = (np.log(high / low) ** 2) / (4 * np.log(2))
-    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
-    vwap_pressure = (close / vwap - 1) / vol_adj
+    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
+    # Normalizing by high-low range to focus on information vs noise
+    intraday_ret = (c / o) - 1
+    overnight_ret = (o / prev_c) - 1
+    range_vol = (h / l) - 1 + 1e-6
+    raw_signal = (intraday_ret + overnight_ret) / range_vol
 
-    # 2. Overnight information risk: Gap signal
-    # Normalize gap by 60-day volatility to stabilize the signal
-    gap = ((open_p / close.shift(1)) - 1) / (TS_STD(open_p / close.shift(1), 60) + 1e-6)
+    # 2. Liquidity weighting: Identify abnormal volume shocks instead of pure size
+    # Dividing turnover by its 20-day mean isolates momentum in liquidity flow
+    turnover_ma = TS_MEAN(t, 20)
+    liquidity_shock = t / (turnover_ma + 1e-9)
+    weighted_signal = raw_signal * liquidity_shock
 
-    # 3. Informed flow: Volume-Price correlation
-    # Identifies regimes where volume confirms price moves
-    flow = CORR(close.pct_change(), volume, 20)
+    # 3. Temporal smoothing to reduce churn while maintaining responsiveness
+    # 30-bar DECAYLINEAR reduces excessive persistence from the 63-bar version
+    smoothed = DECAYLINEAR(weighted_signal, 30)
 
-    # 4. Multi-factor Alpha construction with non-linear interaction
-    # Combining features with SIGNEDPOWER to emphasize tail performance
-    raw_signal = SIGNEDPOWER(vwap_pressure + gap, 1.5) * (1 + flow)
-
-    # 5. Volatility-of-volatility regime filter
-    # Prevents entering positions when market microstructure noise is too high
-    noise_filter = 1 / (TS_STD(vol_adj, 20) + 1e-6)
-    filtered_signal = raw_signal * noise_filter
-
-    # 6. Faster temporal smoothing to capture recent alpha
-    # 15-day window balances responsiveness with T+1 execution constraints
-    smoothed_signal = DECAYLINEAR(filtered_signal, 15)
-
-    # 7. Final normalization for beta-neutral projection
-    return ZSCORE(RANK(smoothed_signal))+    # 4. Rank and ZScore for cross-sectional stability
+    # Ensures the signal is well-behaved for the beta-neutral projection engine
+    return ZSCORE(RANK(smoothed))
```

