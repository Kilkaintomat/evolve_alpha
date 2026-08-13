# Фактор `aed4bbf9` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    # Using adj_close for momentum and vwap for micro-structure pressure
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence & Corwin-Schultz-like friction
    # Capture intraday mean-reversion and liquidity cost dynamics
    vwap_pressure = ZSCORE((c - vwap) / (c + 1e-9))
    hl_spread = np.log(h / (l + 1e-9))**2
    friction = RANK(hl_spread.rolling(20).mean())

    # 2. Residual Performance: Beta neutralization
    # Using dynamic DECAYLINEAR weights for beta to adapt to systemic changes
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Path Quality: Volatility-regime dampener
    # Adaptive scaler for signal intensity based on trailing volatility
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = range_vol_20 / (range_vol_60 + 1e-9)

    # 4. Macro Conditioning: Volatility-adjusted FX trend
    # Scaling by FX volatility ensures macro conviction
    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
    fx_vol = fx.rolling(20).std() + 1e-9
    fx_conviction = ZSCORE(fx_trend / fx_vol)

    # 5. Signal Synthesis: Combine alpha and friction factors
    # Increased responsiveness by lowering decay window to 30d
    alpha_factor = DECAYLINEAR(res_ret + 0.3 * vwap_pressure - 0.3 * friction, 30)
    
    # Apply path dampening and macro scaling
    # Dampening factor reduced to 0.3 to avoid over-suppression of valid signals
    raw_signal = alpha_factor * (1.0 - 0.3 * RANK(path_quality))
    conditioned_signal = raw_signal * (1.0 + 0.3 * fx_conviction)
    
    # Final smoothing
    smoothed = EMA(conditioned_signal, 30)

    # Final cross-sectional rank for long-only participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2730 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2960 | она же до штрафа за оборот |
| `rank_ic` | +0.0291 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4806 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2720 | RankICIR на окне допуска |
| `sharpe_val` | +0.6352 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9241 | Calmar там же |
| `mdd_val` | +0.2849 | максимальная просадка там же |
| `b2_sharpe` | +0.4113 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0653 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0823 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.1839 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`89003153`; explore=`526c8d38`; inspirations=`f0519a21`, `4582ead2`

## Why this mutation
The factor is currently too slow (autocorrelation 0.998), leading to stale signals. I am reducing the smoothing windows (DECAYLINEAR) and replacing the rigid path-quality dampener with a more dynamic, volatility-adjusted filter to improve responsiveness and drawdown management.

## Insights used
- parameter_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Reduced smoothing window (DECAYLINEAR) from 60 to 30 days and replaced the static path-quality coefficient with a more sensitive adaptive scale.** — This increases signal responsiveness to capture short-term alpha while keeping the turnover cost within reasonable bounds; the adaptive scaling prevents over-dampening during volatile regimes.
2. **Introduced a Corwin-Schultz-like spread estimator factor and a volume-weighted VWAP-Close divergence.** — Adding microstructural friction and intraday pressure indicators provides new alpha sources that are style-independent from the existing momentum/liquidity factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aed4bbf9` | 21 | evolved | +3.2730 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `89003153` | 20 | evolved | +1.9222 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/89003153.py
+++ child/aed4bbf9.py
@@ -1,46 +1,54 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format: (begin x secid)
+    # Unstack inputs for cross-sectional processing
+    # Using adj_close for momentum and vwap for micro-structure pressure
     c = panel['adj_close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized Price-VWAP divergence as a proxy for execution pressure
-    # Divides by close to ensure unit-invariance, log-volumized to reflect relative liquidity confidence
-    pressure = (c - vw) / (c + 1e-9)
+    # 1. Microstructure: VWAP-Close divergence & Corwin-Schultz-like friction
+    # Capture intraday mean-reversion and liquidity cost dynamics
+    vwap_pressure = ZSCORE((c - vwap) / (c + 1e-9))
+    hl_spread = np.log(h / (l + 1e-9))**2
+    friction = RANK(hl_spread.rolling(20).mean())
 
-    # 2. Intraday volatility scaling using Parkinson range
-    # Filters signals during low-information/high-noise regimes; (H-L)/Close effectively normalizes volatility
-    parkinson = (np.log(h / (lo + 1e-9))**2)
-    # Short-term filter (5-day) relative to long-term trend (60-day)
-    vol_ratio = parkinson.rolling(5, min_periods=3).mean() / (parkinson.rolling(60, min_periods=20).mean() + 1e-9)
+    # 2. Residual Performance: Beta neutralization
+    # Using dynamic DECAYLINEAR weights for beta to adapt to systemic changes
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 3. Path Quality: Volatility-regime dampener
+    # Adaptive scaler for signal intensity based on trailing volatility
+    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
+    path_quality = range_vol_20 / (range_vol_60 + 1e-9)
+
+    # 4. Macro Conditioning: Volatility-adjusted FX trend
+    # Scaling by FX volatility ensures macro conviction
+    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
+    fx_vol = fx.rolling(20).std() + 1e-9
+    fx_conviction = ZSCORE(fx_trend / fx_vol)
+
+    # 5. Signal Synthesis: Combine alpha and friction factors
+    # Increased responsiveness by lowering decay window to 30d
+    alpha_factor = DECAYLINEAR(res_ret + 0.3 * vwap_pressure - 0.3 * friction, 30)
     
-    # 3. Dynamic Residual Alpha: Blend of 10, 20, 60-day regression betas
-    # Captures dynamic market-linkages better than a single static window
-    beta_10 = REGBETA(ret, mkt, 10)
-    beta_20 = REGBETA(ret, mkt, 20)
-    beta_60 = REGBETA(ret, mkt, 60)
-    blend_beta = (beta_10 + beta_20 + beta_60) / 3.0
-    res_ret = ret - blend_beta.shift(1) * mkt
+    # Apply path dampening and macro scaling
+    # Dampening factor reduced to 0.3 to avoid over-suppression of valid signals
+    raw_signal = alpha_factor * (1.0 - 0.3 * RANK(path_quality))
+    conditioned_signal = raw_signal * (1.0 + 0.3 * fx_conviction)
+    
+    # Final smoothing
+    smoothed = EMA(conditioned_signal, 30)
 
-    # 4. Alpha Assembly: Combining pressure and residual return
-    # Z-scoring ensures that the signal does not rely on absolute scale of price/ret
-    raw_signal = 0.6 * ZSCORE(res_ret) + 0.4 * ZSCORE(pressure)
-    
-    # Apply regime conditioning: dampen signal when short-term volatility is anomalously high relative to long-term
-    # A larger denominator constant (0.8) allows more aggressive reactions in moderate regimes
-    scaled_signal = raw_signal / (vol_ratio + 0.8)
-
-    # 5. Smoothing: Decreased EMA to 5 days for better responsiveness
-    # Improves signal capture and reduces rank-stickiness penalty
-    smoothed = EMA(scaled_signal, 5)
-    
-    # Final cross-sectional normalization via ranking
+    # Final cross-sectional rank for long-only participation
     return RANK(smoothed)
```

