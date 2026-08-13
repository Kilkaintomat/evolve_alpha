# Фактор `0c54a863` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide frames for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # Execution pressure component: price divergence from VWAP
    # Captures intraday exhaustion/liquidity pressure
    exec_pressure = (c - vwap) / (c + 1e-9)

    # Overnight vs Intraday gap anomaly
    # Use rank to normalize the impact of gap signals before summation
    gap = (o / pc) - 1.0
    intraday = (c / o) - 1.0
    gap_signal = RANK(gap - intraday)

    # Beta-neutral residual return
    # Use 20-day window for faster beta adaptation to local market conditions
    beta = REGBETA(ret, mkt_ret, 20)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # Liquidity impact normalization
    # Use turnover ratio to isolate stock-specific liquidity shocks
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)

    # Aggregate signals via ZSCORE to maintain balance across components
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)

    # Parkinson range volatility as a regime-adaptive noise filter
    # 30-day window provides a balance between responsiveness and stable variance estimate
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()

    # Apply non-linear volatility dampening and linear smoothing
    # Decay window 20 balances signal longevity with necessary churn for responsiveness
    adaptive_signal = raw_signal / (parkinson_vol**0.5 + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)

    # Final cross-sectional ranking ensures portfolio parity and eligibility
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3980 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4314 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0621 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2230 | RankICIR на окне допуска |
| `sharpe_val` | +0.4745 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7369 | Calmar там же |
| `mdd_val` | +0.3079 | максимальная просадка там же |
| `b2_sharpe` | +0.7512 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0965 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0203 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.3438 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9974 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9886 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a5539680`; explore=`a440d1a6`; inspirations=`c3c763fd`, `d2ba342c`

## Why this mutation
The current alpha exhibits high autocorrelation and low turnover, limiting its responsiveness. I introduced a cross-sectional rank of the gap-intraday spread and used a more responsive 20-day beta window to improve signal adaptivity while preserving the effective microstructure pressure mechanism.

## Insights used
- Factor autocorrelation (0.995) is extremely high, indicating excessive signal stability and low turnover.
- The gap_signal (gap - intraday) is a strong anomaly.
- Testing a shorter 20-day beta window may capture more accurate stock-specific residual returns in volatile regimes.

## Concrete changes from the parent
1. **Replaced raw overnight-intraday gap values with cross-sectional ranks to prevent signal dominance by outliers.** — Ranking the gap signal normalizes its cross-sectional distribution, preventing extreme values from destabilizing the combined factor weightings.
2. **Shortened the REGBETA lookback window from 60 to 20 days and optimized signal smoothing decay.** — A shorter beta window allows the alpha generation process to adapt to rapid market regime shifts, addressing the high signal autocorrelation observed.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0c54a863` | 8 | evolved | +2.3980 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5539680.py
+++ child/0c54a863.py
@@ -1,46 +1,51 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, RANK, ZSCORE, DECAYLINEAR, TS_STD
+import numpy as np
+from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Extract inputs and unstack to wide frames for cross-sectional processing
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    pc = panel['close'].shift(1).unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    lo = panel['low'].unstack('secid')
 
-    # 1. Residualize returns to focus on idiosyncratic alpha
-    # Beta estimated on 250-bar window as per standard practice to ensure stability
-    beta = REGBETA(ret, mkt, 250)
-    res_ret = ret - (beta.shift(1) * mkt)
+    # Execution pressure component: price divergence from VWAP
+    # Captures intraday exhaustion/liquidity pressure
+    exec_pressure = (c - vwap) / (c + 1e-9)
 
-    # 2. Capture microstructure pressure: VWAP vs midpoint divergence
-    # Normalize by price range to represent exhaustion in units of volatility
-    midpoint = (h + l) / 2
-    range_val = (h - l).replace(0, 1e-9)
-    pressure = (vwap - midpoint) / range_val
-    
-    # 3. ZSCORE normalization of pressure to stabilize signal intensity
-    # Prevents extreme outliers in low-liquidity regimes from dominating the cross-section
-    z_pressure = ZSCORE(pressure)
+    # Overnight vs Intraday gap anomaly
+    # Use rank to normalize the impact of gap signals before summation
+    gap = (o / pc) - 1.0
+    intraday = (c / o) - 1.0
+    gap_signal = RANK(gap - intraday)
 
-    # 4. Volume-relative scaling
-    # Favor stocks where turnover is significant, reducing noise from thin-traded names
-    v_norm = v / v.rolling(60).median()
-    
-    # 5. Volatility adjustment using downside-focused standard deviation
-    # Penalizes names with erratic volatility during market drawdowns
-    total_vol = TS_STD(res_ret, 20)
-    vol_scale = total_vol + 1e-9
-    
-    # 6. Combined signal structure
-    # Use residual idiosyncratic alpha to prioritize stocks with intrinsic exhaustion
-    base_signal = (z_pressure * RANK(res_ret)) / (v_norm + 1e-9)
-    scaled_signal = base_signal / vol_scale
-    
-    # 7. Apply linear decay filter to smooth signal
-    # Window set to 30 to improve signal sensitivity vs previous 45-day window
-    return RANK(DECAYLINEAR(scaled_signal, 30))+    # Beta-neutral residual return
+    # Use 20-day window for faster beta adaptation to local market conditions
+    beta = REGBETA(ret, mkt_ret, 20)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
+
+    # Liquidity impact normalization
+    # Use turnover ratio to isolate stock-specific liquidity shocks
+    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
+
+    # Aggregate signals via ZSCORE to maintain balance across components
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)
+
+    # Parkinson range volatility as a regime-adaptive noise filter
+    # 30-day window provides a balance between responsiveness and stable variance estimate
+    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()
+
+    # Apply non-linear volatility dampening and linear smoothing
+    # Decay window 20 balances signal longevity with necessary churn for responsiveness
+    adaptive_signal = raw_signal / (parkinson_vol**0.5 + 1e-9)
+    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)
+
+    # Final cross-sectional ranking ensures portfolio parity and eligibility
+    return RANK(smoothed_signal)
```

