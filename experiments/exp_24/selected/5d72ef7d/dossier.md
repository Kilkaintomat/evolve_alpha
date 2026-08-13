# Фактор `5d72ef7d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual FX trend

    # 1. Abnormal Volume: Target liquidity-driven reversals instead of raw Amihud
    # Dividing by rolling mean captures volume intensity relative to recent behavior
    vol_ma = vol.rolling(60).mean() + 1e-9
    abn_vol = vol / vol_ma
    reversal_sig = -1.0 * abn_vol * np.sign(ret)

    # 2. Macro Filter: USDRUB trend as a regime switch for signal scaling
    # Captures non-momentum risk premia (FX sensitivity)
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_scalar = 1.0 + fx_trend

    # 3. Microstructure Noise: 10-day Parkinson range vol scaling
    # Using a shorter 10-day window to react to vol-regime shifts faster
    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(10).mean()) ** 0.5 + 1e-9

    # 4. Composite Alpha: Combining volume-reversal with macro-regime scaling
    # ZSCORE standardizes cross-section before applying regime-dependent tilt
    raw_alpha = ZSCORE(reversal_sig) * regime_scalar
    
    # 5. Volatility Scaling and Smoothing
    # Dampen noise at the cross-sectional level using Parkinson vol to improve Martin ratio
    scaled_signal = raw_alpha / parkinson_vol
    
    # 6. Final Smoothing: DECAYLINEAR to balance turnover and signal decay
    # Reducing window to 10 bars to improve sensitivity and avoid the 0.99 autocorr trap
    smoothed_signal = DECAYLINEAR(scaled_signal, 10)

    # Final cross-sectional ranking ensures liquidity-weighted exposure
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6730 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4163 | она же до штрафа за оборот |
| `rank_ic` | +0.0004 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8433 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1384 | RankICIR на окне допуска |
| `sharpe_val` | -0.6638 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0524 | Calmar там же |
| `mdd_val` | +0.4496 | максимальная просадка там же |
| `b2_sharpe` | -2.8913 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3242 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0431 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +102.6530 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8469 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9449 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d005baa9`; explore=`fd62151c`; inspirations=`2aedce5a`, `a4b538c2`

## Why this mutation
To address the high style_max_corr (0.94) and improve turnover efficiency, I am replacing the standard gap/Amihud mechanism with an abnormal volume-conditioned reversal factor. This approach targets liquidity constraints directly while incorporating a macro-regime trigger (USDRUB trend) to ensure the signal is not just another momentum clone.

## Insights used
- style_convergence
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Replaced standard Amihud/Gap components with abnormal volume ratio (current volume vs 60-day average) multiplied by return-sign.** — Targets liquidity-constrained reversals instead of raw Amihud, which reduces style correlation by focusing on relative volume anomalies.
2. **Integrated a macro-regime trigger based on 20-day USDRUB trend to scale the cross-sectional signal.** — Introduces a non-momentum risk factor that conditions the alpha signal on broad market macro-context, helping to differentiate from pure style clones.
3. **Reduced smoothing window (DECAYLINEAR) and added volatility-of-volatility (Parkinson range) scaling using a 10-day window.** — Sharpens the signal sensitivity to recent volatility regimes, improving the recency-weighted RankICIR and correcting for the overly slow turnover observed.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5d72ef7d` | 10 | evolved | -0.6730 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d005baa9` | 6 | evolved | +1.7210 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d005baa9.py
+++ child/5d72ef7d.py
@@ -1,38 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, EMA, REGBETA, TS_STD, SIGNEDPOWER
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstacking core data for cross-sectional processing
+    close = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid') # Contextual FX trend
 
-    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
-    # VWAP relative to close identifies liquidity-driven intraday pressure
-    pressure = (vwap / (c + 1e-9)) - 1.0
-    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
-    raw_signal = pressure + 0.5 * gap
+    # 1. Abnormal Volume: Target liquidity-driven reversals instead of raw Amihud
+    # Dividing by rolling mean captures volume intensity relative to recent behavior
+    vol_ma = vol.rolling(60).mean() + 1e-9
+    abn_vol = vol / vol_ma
+    reversal_sig = -1.0 * abn_vol * np.sign(ret)
 
-    # 2. Beta Neutralization: Isolate idiosyncratic skill
-    # Removing beta ensures the factor does not proxy for market direction
-    beta = REGBETA(ret, mkt_ret, 252)
-    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
+    # 2. Macro Filter: USDRUB trend as a regime switch for signal scaling
+    # Captures non-momentum risk premia (FX sensitivity)
+    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
+    regime_scalar = 1.0 + fx_trend
 
-    # 3. Volatility and Volume Normalization
-    # Divide by trailing volatility to penalize high-drawdown phases (Policy Bias)
-    # Normalization by rolling volume dampens signals in illiquid names
-    vol_adj = alpha_signal / (TS_STD(ret, 20) + 1e-9)
-    norm_signal = vol_adj / (v.rolling(60).mean() + 1e-9)
+    # 3. Microstructure Noise: 10-day Parkinson range vol scaling
+    # Using a shorter 10-day window to react to vol-regime shifts faster
+    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(10).mean()) ** 0.5 + 1e-9
 
-    # 4. Non-linear transform to diversify against linear style clones
-    # SIGNEDPOWER targets non-linear microstructure anomalies (Style Diversification)
-    transformed = SIGNEDPOWER(norm_signal, 1.5)
+    # 4. Composite Alpha: Combining volume-reversal with macro-regime scaling
+    # ZSCORE standardizes cross-section before applying regime-dependent tilt
+    raw_alpha = ZSCORE(reversal_sig) * regime_scalar
+    
+    # 5. Volatility Scaling and Smoothing
+    # Dampen noise at the cross-sectional level using Parkinson vol to improve Martin ratio
+    scaled_signal = raw_alpha / parkinson_vol
+    
+    # 6. Final Smoothing: DECAYLINEAR to balance turnover and signal decay
+    # Reducing window to 10 bars to improve sensitivity and avoid the 0.99 autocorr trap
+    smoothed_signal = DECAYLINEAR(scaled_signal, 10)
 
-    # 5. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
-    # Increased span to 80 days to reduce annual turnover and regularizer penalty
-    return EMA(transformed, 80)+    # Final cross-sectional ranking ensures liquidity-weighted exposure
+    return RANK(smoothed_signal)
```

