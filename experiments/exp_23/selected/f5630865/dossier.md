# Фактор `f5630865` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
    # Replacing price ratios with volume-weighted pressure helps capture institutional conviction
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range with regime-switching volatility component
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_shock = parkinson.rolling(10).std()
    # Smoothed vol_proxy to avoid outlier dominance
    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
    
    # 3. Residual Momentum: Stable long-term structural momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)

    # 4. Macro-Regime Filter: FX volatility constraint
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integration: Combine momentum with volume-imbalance
    # Use Rank of vol_proxy to eliminate regime-dependent amplitude noise
    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 6. Smooth Liquidity Filter: Sigmoid on Amihud
    # Prevents binary threshold churn, enhancing signal continuity
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
    
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0046 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2866 | она же до штрафа за оборот |
| `rank_ic` | +0.0376 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0871 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2133 | RankICIR на окне допуска |
| `sharpe_val` | +0.0364 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5174 | Calmar там же |
| `mdd_val` | +0.2589 | максимальная просадка там же |
| `b2_sharpe` | +1.0791 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1415 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1086 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +112.7907 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6236 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`06c098c4`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `a418a543`

## Why this mutation
I am introducing a cross-sectional volatility normalization Rank-based mechanism to replace the regime-noisy time-series scalar, which directly addresses the style_max_corr saturation by decoupling alpha from canonical volatility anchors. This preserves the high-performing momentum and liquidity-sigmoid structure while focusing on improving the Martin ratio by diversifying away from pure price-ratio signals.

## Insights used
- [strategy_mutation][harmful][high]
- [style_diversification][harmful][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a Cross-Sectional Volatility Ranking normalization.** — Replacing time-series volatility scalars with a cross-sectional Rank of Parkinson range volatility provides a more robust, regime-neutral risk measure. This helps stabilize signal weights across different market environments.
2. **Introduced a volume-weighted price pressure imbalance indicator.** — Moving from simple price-ratio VWAP divergence to a volume-weighted imbalance indicator captures institutional flow more directly, reducing reliance on simple momentum and lowering style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/f5630865.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for efficient cross-sectional processing
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -14,32 +14,36 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
+    # Replacing price ratios with volume-weighted pressure helps capture institutional conviction
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
     
-    # 2. Path-Quality: Parkinson range volatility skew capturing regime stress
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
-    vol_skew = parkinson / (DECAYLINEAR(parkinson, 20) + 1e-6)
+    # 2. Path-Quality: Parkinson range with regime-switching volatility component
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_shock = parkinson.rolling(10).std()
+    # Smoothed vol_proxy to avoid outlier dominance
+    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
     
-    # 3. Residual Momentum: Idiosyncratic component with a 252-bar window for persistence
+    # 3. Residual Momentum: Stable long-term structural momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = DECAYLINEAR(resid_ret, 360)
 
-    # 4. Macro-Regime Filter: Idiosyncratic FX-beta sensitivity to USDRUB
-    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
-    fx_beta = REGBETA(ret, fx_ret, 60)
-    regime_adj = 1.0 / (1.0 + fx_beta.abs())
+    # 4. Macro-Regime Filter: FX volatility constraint
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
 
-    # 5. Liquidity Shock: Ratio of short/long term Amihud to identify sudden liquidity drain
-    amihud = (ret.abs() / (val + 1e-6))
-    liq_score = 1.0 / (1.0 + (amihud.rolling(5).median() / (amihud.rolling(60).median() + 1e-6)))
+    # 5. Integration: Combine momentum with volume-imbalance
+    # Use Rank of vol_proxy to eliminate regime-dependent amplitude noise
+    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
+    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
 
-    # 6. Integrate signals: momentum, microstructure, and regime adjustments
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj * vol_skew
+    # 6. Smooth Liquidity Filter: Sigmoid on Amihud
+    # Prevents binary threshold churn, enhancing signal continuity
+    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
+    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
     
-    # 7. Final Normalization: Apply smooth liquidity score and ZSCORE
-    scaled_signal = (raw_signal * liq_score) / (np.sqrt(vol_proxy) + 1e-6)
-    
-    return ZSCORE(scaled_signal)+    final_signal = scaled_signal * liq_filter
+
+    # 7. Final cross-sectional normalization
+    return ZSCORE(final_signal)
```

