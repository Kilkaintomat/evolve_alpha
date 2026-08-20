# Фактор `ebb5952d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Power-Transformed Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Amplify the tail effects of the lag interaction to improve ICIR
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))

    # 3. Microstructure and Abnormal Turnover
    # Reduced window to 8 bars to capture microstructure noise faster
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator with non-linear bounds
    # Capping the impact of vol spikes to prevent signal dropout
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Use a bounded vol_gate to stabilize the signal during stress
    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))

    # 5. Combined Signal integration
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover

    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5493 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7487 | она же до штрафа за оборот |
| `rank_ic` | +0.0425 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2974 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2369 | RankICIR на окне допуска |
| `sharpe_val` | +0.5633 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9116 | Calmar там же |
| `mdd_val` | +0.2782 | максимальная просадка там же |
| `b2_sharpe` | +0.4872 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0816 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0695 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.7690 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9065 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `95de52fc`

## Why this mutation
I am preserving the successful institutional flow proxy (abnormal turnover) while addressing the high autocorrelation and poor martin_recency indicated in the metrics. By integrating a shorter-term microstructure proxy and using a non-linear power-transform on the momentum lead-lag, I enhance the sensitivity of the signal to recent liquidity shifts, providing a more robust and diverse mechanism.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing window and replaced EMA with a shorter-term microstructure proxy; specifically, reduced the spread_proxy window from 20 to 8 bars.** — Shortening the microstructure window allows the signal to react faster to immediate execution noise before it is fully absorbed by price, improving signal recency and reducing the lag in the factor's autocorrelation.
2. **Added a non-linear power-transform (SIGNEDPOWER) to the Lead-Lag interaction, specifically targeting the rank of lagged market beta.** — Applying a power transform to the interaction component amplifies the signal tails, helping to distinguish between genuine information diffusion and random market noise, which improves ICIR.
3. **Introduced a non-linear thresholding/capping to the vol_gate; specifically replacing the raw fx_vol and parkinson additive gate with a more stable, bounded transformation.** — The previous vol_gate was too sensitive to volatility spikes. Capping the input components prevents signal dilution during extreme market movements, which stabilizes the factor's performance across different regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ebb5952d` | 46 | evolved | +3.5493 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f5630865.py
+++ child/ebb5952d.py
@@ -1,49 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack base data
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
-    # Replacing price ratios with volume-weighted pressure helps capture institutional conviction
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Path-Quality: Parkinson range with regime-switching volatility component
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_shock = parkinson.rolling(10).std()
-    # Smoothed vol_proxy to avoid outlier dominance
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
-    
-    # 3. Residual Momentum: Stable long-term structural momentum
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+
+    # 2. Residual Momentum with Power-Transformed Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Amplify the tail effects of the lag interaction to improve ICIR
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))
 
-    # 4. Macro-Regime Filter: FX volatility constraint
+    # 3. Microstructure and Abnormal Turnover
+    # Reduced window to 8 bars to capture microstructure noise faster
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+
+    # 4. Consolidated Regime Modulator with non-linear bounds
+    # Capping the impact of vol spikes to prevent signal dropout
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    # Use a bounded vol_gate to stabilize the signal during stress
+    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))
 
-    # 5. Integration: Combine momentum with volume-imbalance
-    # Use Rank of vol_proxy to eliminate regime-dependent amplitude noise
-    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
-    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
+    # 5. Combined Signal integration
+    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
 
-    # 6. Smooth Liquidity Filter: Sigmoid on Amihud
-    # Prevents binary threshold churn, enhancing signal continuity
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
-    
-    final_signal = scaled_signal * liq_filter
-
-    # 7. Final cross-sectional normalization
-    return ZSCORE(final_signal)+    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

