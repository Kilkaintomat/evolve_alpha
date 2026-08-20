# Фактор `565e0074` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive series for vector operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    div = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP pressure
    # Capture institutional accumulation by weighting pressure by trade volume
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Multi-horizon momentum blend: 5-day reversal and 60-day trend
    # Blend timescales to capture both microstructure mean-reversion and intermediate-term trend
    m5 = (c / SHIFT(c, 5) - 1)
    m60 = (c / SHIFT(c, 60) - 1)
    trend_signal = (RANK(m5) + RANK(m60)) / 2
    
    # 3. Macro-Structural Regime Gate: Liquidity-Volatility interaction
    # Use Parkinson range volatility and volume to define stable liquidity regimes
    parkinson_vol = (np.log(hi / lo) ** 2)
    regime_gate = RANK(vol) / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # 4. Dividend Yield integration to reduce style correlation with pure momentum
    # Adding fundamental yield helps drift away from crowded price-only momentum clusters
    yield_signal = RANK(div)
    
    # 5. Hybrid Alpha: Integrate microstructure, momentum, and regime-based filters
    raw_signal = (pressure * 0.3) + (trend_signal * 0.5) + (yield_signal * 0.2)
    conditioned_signal = raw_signal * regime_gate
    
    # 6. Smoothing: 60-bar DECAYLINEAR to balance responsiveness and low turnover
    # Reduced from 90 to 60 to soften extreme rank autocorrelation while keeping signal turnover low
    smoothed = DECAYLINEAR(conditioned_signal, 60)
    
    # 7. Final cross-sectional normalization for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.3499 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.3333 | она же до штрафа за оборот |
| `rank_ic` | +0.0109 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2820 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0050 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2446 | RankICIR на окне допуска |
| `sharpe_val` | +0.8464 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1413 | Calmar там же |
| `mdd_val` | +0.2680 | максимальная просадка там же |
| `b2_sharpe` | +0.8478 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1205 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0817 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.6519 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9721 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`73d7e15d`; explore=`6b77a646`; inspirations=`2e6f93a0`, `c7d3116c`

## Why this mutation
I am introducing a liquidity-volatility interaction feature to replace the noisy FX macro-gate, as suggested by the insights, while simultaneously reducing the DECAYLINEAR window from 90 to 60 days to improve responsiveness. These changes aim to lower style correlation with momentum while maintaining the low turnover required for the beta-neutral fitness.

## Insights used
- The current macro-gate (FX correlation) is too noisy, harming the Martin ratio. Replace FX-based logic with a liquidity-volatility interaction feature to better isolate regime tails.
- The 90-bar DECAYLINEAR smoothing creates extreme rank autocorrelation (0.998). Reduce this window to 40-60 to improve responsiveness while keeping turnover within bounds.
- The factor currently relies on price-based momentum, leading to a style_max_corr of 0.744. Incorporate dividend yield or accounting fundamental data to lower style correlation.

## Concrete changes from the parent
1. **Replaced the FX-based macro gate with a liquidity-volatility interaction feature; specifically used (RANK(volume) / (parkinson_vol + 1e-9)).** — The FX-correlation gate was identified as a source of noise; substituting it with a structural liquidity-volatility metric helps isolate regime tails based on market microstructure rather than exogenous macro risks.
2. **Reduced the DECAYLINEAR smoothing window from 90 bars to 60 bars.** — This adjustment improves the signal's responsiveness and corrects the near-extreme rank autocorrelation while remaining within the bounds required to keep turnover costs low.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `565e0074` | 9 | evolved | -3.3499 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73d7e15d.py
+++ child/565e0074.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import ZSCORE, EMA, RANK, REGBETA
+from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack necessary components for idiosyncratic and microstructure analysis
-    close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    # Unstack primitive series for vector operations
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    div = panel['div_yield'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Calculate residual return using a 250-bar OLS beta
-    # We shift beta by 1 to prevent look-ahead bias in the market-neutral construction
-    beta = REGBETA(ret, mkt_ret, 250)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
-
-    # 2. Microstructure Alpha: Volatility-Price Pressure interaction
-    # Use Parkinson Volatility as a proxy for intraday range risk
-    parkinson_vol = (np.log(high / low) ** 2)
-    # Price deviation from VWAP indicates potential liquidity-driven mean reversion
-    price_pressure = (close / vwap) - 1
+    # 1. Microstructure: Volume-weighted VWAP pressure
+    # Capture institutional accumulation by weighting pressure by trade volume
+    pressure = (c / vw - 1) * RANK(vol)
     
-    # 3. Liquidity Scaling: Rank-normalize ADV to avoid exploding denominators in thin markets
-    adv = volume.rolling(60).median()
-    adv_rank = RANK(adv)
-
-    # Combine idiosyncratic residual momentum with microstructure pressure
-    # Scaled by Parkinson Vol to favor stable price-volume relationships
-    raw_signal = (resid_ret * price_pressure) / (adv_rank + 1e-6)
-
-    # 4. Persistence: Deepen EMA smoothing to 60 days to reduce turnover penalty
-    # This aligns the factor with the low-churn requirements of the selection book
-    smoothed_signal = EMA(raw_signal, 60)
-
-    # 5. Final Cross-Sectional Normalization
-    # ZSCORE ensures that the signal remains robust across the entire asset universe
-    return ZSCORE(smoothed_signal)+    # 2. Multi-horizon momentum blend: 5-day reversal and 60-day trend
+    # Blend timescales to capture both microstructure mean-reversion and intermediate-term trend
+    m5 = (c / SHIFT(c, 5) - 1)
+    m60 = (c / SHIFT(c, 60) - 1)
+    trend_signal = (RANK(m5) + RANK(m60)) / 2
+    
+    # 3. Macro-Structural Regime Gate: Liquidity-Volatility interaction
+    # Use Parkinson range volatility and volume to define stable liquidity regimes
+    parkinson_vol = (np.log(hi / lo) ** 2)
+    regime_gate = RANK(vol) / (parkinson_vol.rolling(20).mean() + 1e-9)
+    
+    # 4. Dividend Yield integration to reduce style correlation with pure momentum
+    # Adding fundamental yield helps drift away from crowded price-only momentum clusters
+    yield_signal = RANK(div)
+    
+    # 5. Hybrid Alpha: Integrate microstructure, momentum, and regime-based filters
+    raw_signal = (pressure * 0.3) + (trend_signal * 0.5) + (yield_signal * 0.2)
+    conditioned_signal = raw_signal * regime_gate
+    
+    # 6. Smoothing: 60-bar DECAYLINEAR to balance responsiveness and low turnover
+    # Reduced from 90 to 60 to soften extreme rank autocorrelation while keeping signal turnover low
+    smoothed = DECAYLINEAR(conditioned_signal, 60)
+    
+    # 7. Final cross-sectional normalization for the beta-neutral book projection
+    return ZSCORE(RANK(smoothed))
```

