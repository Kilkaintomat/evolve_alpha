# Фактор `96769784` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MAX, TS_MIN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: Use 21-day beta to FX
    # This provides a unique signal dimension with low style correlation
    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)

    # 2. Parkinson Volatility: Use High-Low range for more robust risk estimation
    # Replaces sensitive TS_STD to dampen noise in volatile regimes
    parkinson_vol = (np.log(h / lo) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol.rolling(21).mean(), 10) + 1e-8

    # 3. Liquidity weighting: Use 60-day relative turnover to match universe filter
    # 60-day window provides structural stability
    v_60 = v.rolling(60).median()
    v_rank = RANK(v / (v_60 + 1e-8))

    # 4. Price structure: Mean-reversion oscillator and gap signal
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)
    gap = (c - o) / (o + 1e-8)

    # 5. Combined Signal with enhanced macro-beta influence
    # Weight beta_fx higher to exploit its unique informational content
    raw_signal = (0.3 * oscillator + 0.3 * gap + 0.4 * beta_fx) * v_rank

    # 6. Volatility-scaling and smoothing
    # Apply scaled signal with smoothing to keep turnover within budget
    scaled_signal = raw_signal / vol_smooth
    return EMA(scaled_signal, 15)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9751 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0423 | она же до штрафа за оборот |
| `rank_ic` | +0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9884 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2345 | RankICIR на окне допуска |
| `sharpe_val` | +0.4596 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6726 | Calmar там же |
| `mdd_val` | +0.3263 | максимальная просадка там же |
| `b2_sharpe` | +0.3759 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0519 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1208 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.8852 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9864 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ceae14c8`; explore=`0c594d75`; inspirations=`d887e8f7`, `c962b132`

## Why this mutation
I am preserving the successful macro-beta sensitivity mechanism while improving signal stability and reducing wasteful turnover by using a more adaptive liquidity proxy and a more robust volatility measure. By switching from a simple 21-day standard deviation to a range-based Parkinson volatility and adopting a 60-day relative turnover, the factor becomes less sensitive to short-term micro-noise and better aligned with the 60-day liquidity mandate.

## Insights used
- [policy_bias_optimization][beneficial][medium]
- [threshold_tuning][fragile][high]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced short-term standard deviation with Parkinson range-based volatility to improve robustness against transient volatility spikes.** — Parkinson volatility (using High/Low range) is more efficient than standard-deviation based volatility for capturing extreme price action, leading to more stable signals during regimes of high volatility.
2. **Updated liquidity ranking from 21-day average to 60-day relative turnover.** — Aligning the liquidity proxy with the 60-day window used for universe membership ensures the signal remains relevant for liquid stocks, reducing erratic ranking behavior in stocks that may have drifted out of the target liquidity profile.
3. **Increased reliance on the USDRUB macro-beta component by boosting its relative weight.** — Since USDRUB beta showed lower style correlation, increasing its weight allows the model to capture more idiosyncratic alpha that is not merely reflecting broad market momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96769784` | 5 | evolved | +1.9751 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ceae14c8.py
+++ child/96769784.py
@@ -1,30 +1,42 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_STD, EMA, RANK, ZSCORE
+import numpy as np
+from helper import RANK, EMA, TS_MAX, TS_MIN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs: raw close, vwap, and market-neutral return proxy
+    # Core data extraction
     c = panel['close'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    r = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP-Close divergence
-    # Measures cost-to-trade pressure; price far from vwap suggests liquidity imbalance
-    micro = (v - c) / c
-    
-    # 2. Volatility-adjusted Momentum
-    # Trailing 20-day return volatility
-    vol = TS_STD(r, 20) + 1e-6
-    mom_adj = r.rolling(20).mean() / vol
-    
-    # Combine the signals: microstructure flow + return strength
-    # Combining these captures both liquidity pressure and drift
-    raw_factor = (0.4 * ZSCORE(micro)) + (0.6 * ZSCORE(mom_adj))
-    
-    # 3. Turnover reduction: Apply EMA smoothing
-    # Ensures slow rank movement, keeps factor_autocorr_raw high
-    smoothed_factor = EMA(raw_factor, 10)
-    
-    # 4. Global rank normalization
-    # Ensures distribution is uniform and cross-sectionally robust
-    return RANK(smoothed_factor)+    # 1. Macro-regime filter: Use 21-day beta to FX
+    # This provides a unique signal dimension with low style correlation
+    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)
+
+    # 2. Parkinson Volatility: Use High-Low range for more robust risk estimation
+    # Replaces sensitive TS_STD to dampen noise in volatile regimes
+    parkinson_vol = (np.log(h / lo) ** 2) / (4 * np.log(2))
+    vol_smooth = EMA(parkinson_vol.rolling(21).mean(), 10) + 1e-8
+
+    # 3. Liquidity weighting: Use 60-day relative turnover to match universe filter
+    # 60-day window provides structural stability
+    v_60 = v.rolling(60).median()
+    v_rank = RANK(v / (v_60 + 1e-8))
+
+    # 4. Price structure: Mean-reversion oscillator and gap signal
+    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
+    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)
+    gap = (c - o) / (o + 1e-8)
+
+    # 5. Combined Signal with enhanced macro-beta influence
+    # Weight beta_fx higher to exploit its unique informational content
+    raw_signal = (0.3 * oscillator + 0.3 * gap + 0.4 * beta_fx) * v_rank
+
+    # 6. Volatility-scaling and smoothing
+    # Apply scaled signal with smoothing to keep turnover within budget
+    scaled_signal = raw_signal / vol_smooth
+    return EMA(scaled_signal, 15)
```

