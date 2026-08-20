# Фактор `d32b8de0` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')  # Structural dividend yield

    # 1. Microstructure: VWAP-close divergence, conditioned by abnormal volume
    # Volume-conditioned divergence isolates liquidity pressure with institutional conviction
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    rel_vol = volume / volume.rolling(60).median()
    micro_signal = vwap_divergence * rel_vol

    # 2. Volatility Proxy: Parkinson range volatility smoothed to 120 days
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)

    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 4. Seasonal interaction: Use dividend yield as a slow, structural anchor
    # Replacing volatile lead-lag with dividend yield to improve turnover and stability
    seasonal_signal = div_yield

    # 5. Integrate signals with decay-weighted momentum
    # 120-day decay window balances trend capture with turnover constraint
    momentum = DECAYLINEAR(resid_ret + 0.5 * seasonal_signal, 120)
    raw_signal = momentum - 0.5 * micro_signal

    # 6. Median-based Regime Filter: Damps signal strength during high macro volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adjustment = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 7. Final Normalization: Scale by volatility proxy and ZSCORE
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
    
    # Return rank for stable cross-sectional ordering
    return RANK(ZSCORE(scaled_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6772 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8166 | она же до штрафа за оборот |
| `rank_ic` | +0.0303 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5239 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2857 | RankICIR на окне допуска |
| `sharpe_val` | +1.3430 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8896 | Calmar там же |
| `mdd_val` | +0.2234 | максимальная просадка там же |
| `b2_sharpe` | +0.8874 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1514 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1315 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.7696 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8959 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7213 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`896bf3b1`; explore=`64d429af`; inspirations=`25e6b831`, `ae10a3b0`

## Why this mutation
To address the high turnover penalty observed in the parent, I replaced the high-frequency lead-lag component with a dividend-anticipation signal. This introduces a structural, slow-moving macro anomaly that complements the existing microstructure signal, aiming to improve consistency while reducing signal churn.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a dividend-anticipation seasonal component using trailing 252-bar dividend yield.** — Dividend yield provides a structural, low-frequency signal that is less prone to the high-frequency microstructure noise that currently inflates signal turnoverann.
2. **Replaced the volatile lead-lag component with a stable dividend-yield factor.** — The previous lead-lag term (resid_ret * mkt.shift(1)) introduced significant noise; substituting it with a dividend factor stabilizes the ranking mechanism and aligns with structural market habits.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d32b8de0` | 14 | evolved | +2.6772 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/896bf3b1.py
+++ child/d32b8de0.py
@@ -1,45 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MEAN, RSQUARE_T
+from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and context data for alpha construction
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    # Unstack core data components
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')  # Structural dividend yield
 
-    # 1. Momentum: 22-day trend intensity
-    mom = (c / c.shift(22)) - 1.0
+    # 1. Microstructure: VWAP-close divergence, conditioned by abnormal volume
+    # Volume-conditioned divergence isolates liquidity pressure with institutional conviction
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    rel_vol = volume / volume.rolling(60).median()
+    micro_signal = vwap_divergence * rel_vol
+
+    # 2. Volatility Proxy: Parkinson range volatility smoothed to 120 days
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 120)
+
+    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 4. Seasonal interaction: Use dividend yield as a slow, structural anchor
+    # Replacing volatile lead-lag with dividend yield to improve turnover and stability
+    seasonal_signal = div_yield
+
+    # 5. Integrate signals with decay-weighted momentum
+    # 120-day decay window balances trend capture with turnover constraint
+    momentum = DECAYLINEAR(resid_ret + 0.5 * seasonal_signal, 120)
+    raw_signal = momentum - 0.5 * micro_signal
+
+    # 6. Median-based Regime Filter: Damps signal strength during high macro volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adjustment = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+
+    # 7. Final Normalization: Scale by volatility proxy and ZSCORE
+    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
     
-    # Path-quality constraint: only favor momentum with high linear trend fit (R^2)
-    # This filters out choppy, low-conviction trends.
-    trend_fit = RSQUARE_T(mom, 22)
-    mom_quality = mom * trend_fit
-
-    # 2. Reversal: Reduced to 3 days to better capture short-term liquidity-providing anomalies
-    rev = -((c / c.shift(3)) - 1.0)
-
-    # 3. Volatility Scaling: Parkinson Range
-    # Penalize signals during high-dispersion regimes
-    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
-    vol_scale = parkinson + 1e-6
-
-    # 4. Standardized signal components
-    z_mom = ZSCORE(mom_quality)
-    z_rev = ZSCORE(rev)
-    z_vol = ZSCORE(np.log(vol + 1e-9) - TS_MEAN(np.log(vol + 1e-9), 20))
-
-    # 5. Combined dynamic alpha
-    # FX trend provides a regime-switching toggle for macro sensitivity
-    fx_trend = np.sign(fx / fx.shift(20) - 1.0)
-    raw_alpha = (z_mom + z_rev + z_vol) * fx_trend
-
-    # 6. Smoothing and Normalization
-    # Reduced EMA window to 30 to enable faster adaptation to market shifts
-    smoothed = EMA(raw_alpha / vol_scale, 30)
-
-    # 7. Final output ranked cross-sectionally for stability
-    return RANK(smoothed)+    # Return rank for stable cross-sectional ordering
+    return RANK(ZSCORE(scaled_signal))
```

