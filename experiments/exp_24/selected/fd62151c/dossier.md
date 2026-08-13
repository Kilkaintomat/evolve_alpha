# Фактор `fd62151c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = panel['close'].shift(1).unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Overnight Information: Normalized gap return
    # Captures overnight information friction; normalized by recent volatility
    gap = (open_p / prev_close) - 1.0
    gap_vol = TS_STD(ret, 20) + 1e-9
    gap_signal = gap / gap_vol

    # 2. Liquidity Impact: Smoothed Amihud-style measure
    # Uses rolling mean of volume to stabilize denominator and reduce outlier spikes
    abs_ret = ret.abs()
    val_smoothed = TS_MEAN(val, 20) + 1e-9
    amihud = abs_ret / val_smoothed

    # 3. Microstructure Noise: Parkinson range volatility
    # Using 15-day window for regime-adaptive scaling of signal strength
    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(15).mean()) ** 0.5 + 1e-9

    # 4. Aggregation: Combine signals into a Z-scored composite
    # We subtract Amihud to prioritize liquid momentum and add gap for reversal/diffusion
    raw_signal = ZSCORE(gap_signal) - ZSCORE(amihud)
    
    # 5. Volatility Scaling & Smoothing
    # Dampen noise at the cross-sectional level using Parkinson vol and linear decay
    scaled_signal = raw_signal / parkinson_vol
    smoothed_signal = DECAYLINEAR(scaled_signal, 15)

    # Final cross-sectional ranking ensures liquidity-weighted exposure
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3454 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3880 | она же до штрафа за оборот |
| `rank_ic` | +0.0098 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5827 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1618 | RankICIR на окне допуска |
| `sharpe_val` | +0.1994 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5390 | Calmar там же |
| `mdd_val` | +0.3076 | максимальная просадка там же |
| `b2_sharpe` | -1.0344 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1460 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0381 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.0289 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9917 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9943 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0c54a863`; explore=`1f41df17`; inspirations=`fadc2323`, `970cf473`

## Why this mutation
To improve upon the parent's low fitness and high turnover, I am replacing the rigid, macro-tilted microstructure logic with a more resilient, multi-factor framework. By integrating a volatility-normalized momentum component with a liquidity-sensitive Amihud-style impact measure, the factor balances responsiveness with signal stability, addressing the harmful autocorrelation and low IC observed in the lineage.

## Insights used
- Factor is overly slow (autocorr 0.991) and signal_turnover_ann (21.8) indicate excessive smoothing.
- The spread denominator (spread + 1e-9) is unstable. Add a small rolling mean to the spread to dampen spikes.
- The current mechanism combines microstructure noise with macro-regimes. Introduce an overnight gap component (open/close) to contrast with the existing intraday price-volume correlation.

## Concrete changes from the parent
1. **Integrated an overnight gap return component normalized by realized volatility to capture overnight information diffusion.** — Overnight price moves often contain unique information not present in intraday trade, providing a diversifying signal to existing price-volume correlation metrics.
2. **Replaced the volatile Corwin-Schultz spread proxy with a smoothed Amihud-style liquidity impact measure.** — Amihud's ratio (absolute return over ruble volume) is a well-established proxy for liquidity risk; smoothing its denominator reduces the noise-to-signal ratio that previously caused high autocorrelation.
3. **Adopted a 15-day rolling Parkinson volatility window for noise-adaptive scaling.** — Shortening the volatility window from 30+ days to 15 allows the factor to capture regime changes more quickly, preventing the damping of signals during sudden market shifts while maintaining enough stability to avoid churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fd62151c` | 9 | evolved | +1.3454 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0c54a863` | 8 | evolved | +2.3980 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0c54a863.py
+++ child/fd62151c.py
@@ -1,51 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs and unstack to wide frames for cross-sectional processing
+    # Unstacking inputs for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = panel['close'].shift(1).unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    pc = panel['close'].shift(1).unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    l = panel['low'].unstack('secid')
 
-    # Execution pressure component: price divergence from VWAP
-    # Captures intraday exhaustion/liquidity pressure
-    exec_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Overnight Information: Normalized gap return
+    # Captures overnight information friction; normalized by recent volatility
+    gap = (open_p / prev_close) - 1.0
+    gap_vol = TS_STD(ret, 20) + 1e-9
+    gap_signal = gap / gap_vol
 
-    # Overnight vs Intraday gap anomaly
-    # Use rank to normalize the impact of gap signals before summation
-    gap = (o / pc) - 1.0
-    intraday = (c / o) - 1.0
-    gap_signal = RANK(gap - intraday)
+    # 2. Liquidity Impact: Smoothed Amihud-style measure
+    # Uses rolling mean of volume to stabilize denominator and reduce outlier spikes
+    abs_ret = ret.abs()
+    val_smoothed = TS_MEAN(val, 20) + 1e-9
+    amihud = abs_ret / val_smoothed
 
-    # Beta-neutral residual return
-    # Use 20-day window for faster beta adaptation to local market conditions
-    beta = REGBETA(ret, mkt_ret, 20)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
+    # 3. Microstructure Noise: Parkinson range volatility
+    # Using 15-day window for regime-adaptive scaling of signal strength
+    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(15).mean()) ** 0.5 + 1e-9
 
-    # Liquidity impact normalization
-    # Use turnover ratio to isolate stock-specific liquidity shocks
-    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
+    # 4. Aggregation: Combine signals into a Z-scored composite
+    # We subtract Amihud to prioritize liquid momentum and add gap for reversal/diffusion
+    raw_signal = ZSCORE(gap_signal) - ZSCORE(amihud)
+    
+    # 5. Volatility Scaling & Smoothing
+    # Dampen noise at the cross-sectional level using Parkinson vol and linear decay
+    scaled_signal = raw_signal / parkinson_vol
+    smoothed_signal = DECAYLINEAR(scaled_signal, 15)
 
-    # Aggregate signals via ZSCORE to maintain balance across components
-    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)
-
-    # Parkinson range volatility as a regime-adaptive noise filter
-    # 30-day window provides a balance between responsiveness and stable variance estimate
-    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()
-
-    # Apply non-linear volatility dampening and linear smoothing
-    # Decay window 20 balances signal longevity with necessary churn for responsiveness
-    adaptive_signal = raw_signal / (parkinson_vol**0.5 + 1e-9)
-    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)
-
-    # Final cross-sectional ranking ensures portfolio parity and eligibility
+    # Final cross-sectional ranking ensures liquidity-weighted exposure
     return RANK(smoothed_signal)
```

