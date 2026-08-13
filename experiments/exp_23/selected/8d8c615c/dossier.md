# Фактор `8d8c615c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility log-squared range with cross-sectional normalization
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    # Use cross-sectional rank for volatility to normalize risk without time-series noise
    vol_proxy = RANK(parkinson.rolling(60).mean())
    
    # 3. Residual Momentum: Use a multi-window EWMA blend to drive persistent momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integrate signal components with liquidity-rank weighting
    # Cross-sectional rank of value ensures illiquid assets don't dominate the signal
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    liq_filter = RANK(val) 
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    scaled_signal = (raw_signal * liq_filter) / (vol_proxy + 1e-6)
    
    # 7. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7915 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1213 | она же до штрафа за оборот |
| `rank_ic` | +0.0361 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9776 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2267 | RankICIR на окне допуска |
| `sharpe_val` | +0.4775 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7674 | Calmar там же |
| `mdd_val` | +0.2942 | максимальная просадка там же |
| `b2_sharpe` | +1.2564 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1892 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +131.8949 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6667 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8558 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`06c098c4`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `c66cb8ce`

## Why this mutation
This evolution refines the existing momentum-microstructure signal by adding a cross-sectional liquidity rank component to dampen the impact of illiquid names, while simultaneously smoothing the momentum signal with an EWMA-based decay structure. These adjustments target the high turnover and liquidity volatility observed in the lineage, aiming to enhance the RankICIR by reducing noise and improving signal persistence.

## Insights used
- Factor turnover is high (112.1) relative to autocorrelation (0.611), leading to a high regularizer penalty (0.280). Shift towards a slower signal by increasing DECAYLINEAR windows or adding EWMA smoothing.
- The Parkinson volatility component is currently scaled by a rolling median FX vol. Try using a cross-sectional volatility cross-rank to normalize risk rather than time-series scalars that might be regime-noisy.

## Concrete changes from the parent
1. **Implemented cross-sectional RANK-based liquidity weighting and enhanced momentum smoothing using EWMA.** — Replacing time-series scalars with cross-sectional ranks reduces sensitivity to market-wide regime noise, while EWMA smoothing on the momentum component provides a more responsive yet stable trend signal, directly addressing the turnover and autocorrelation imbalance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8d8c615c` | 19 | evolved | +2.7915 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/06c098c4.py
+++ child/8d8c615c.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for efficient cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -17,29 +17,27 @@
     # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
     vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
     
-    # 2. Path-Quality: Parkinson range volatility skew capturing regime stress
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
-    vol_skew = parkinson / (DECAYLINEAR(parkinson, 20) + 1e-6)
+    # 2. Path-Quality: Parkinson range volatility log-squared range with cross-sectional normalization
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    # Use cross-sectional rank for volatility to normalize risk without time-series noise
+    vol_proxy = RANK(parkinson.rolling(60).mean())
     
-    # 3. Residual Momentum: Idiosyncratic component with a 252-bar window for persistence
+    # 3. Residual Momentum: Use a multi-window EWMA blend to drive persistent momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = EMA(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Idiosyncratic FX-beta sensitivity to USDRUB
-    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
-    fx_beta = REGBETA(ret, fx_ret, 60)
-    regime_adj = 1.0 / (1.0 + fx_beta.abs())
+    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
 
-    # 5. Liquidity Shock: Ratio of short/long term Amihud to identify sudden liquidity drain
-    amihud = (ret.abs() / (val + 1e-6))
-    liq_score = 1.0 / (1.0 + (amihud.rolling(5).median() / (amihud.rolling(60).median() + 1e-6)))
-
-    # 6. Integrate signals: momentum, microstructure, and regime adjustments
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj * vol_skew
+    # 5. Integrate signal components with liquidity-rank weighting
+    # Cross-sectional rank of value ensures illiquid assets don't dominate the signal
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    liq_filter = RANK(val) 
     
-    # 7. Final Normalization: Apply smooth liquidity score and ZSCORE
-    scaled_signal = (raw_signal * liq_score) / (np.sqrt(vol_proxy) + 1e-6)
+    # 6. Normalize by volatility proxy and apply liquidity filter
+    scaled_signal = (raw_signal * liq_filter) / (vol_proxy + 1e-6)
     
+    # 7. Final cross-sectional normalization for a stable ranking
     return ZSCORE(scaled_signal)
```

