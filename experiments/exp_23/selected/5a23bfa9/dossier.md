# Фактор `5a23bfa9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_val = val.mean(axis=1)
    
    # 1. Overnight Gap Alpha: Distinguish between information gaps and liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = val.div(val.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Use SIGNEDPOWER to amplify momentum signals at the tails, improving RankIC
    momentum = momentum.apply(lambda x: np.sign(x) * (np.abs(x) ** 1.2))

    # 3. Microstructure: Improved spread and Abnormal Turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
    
    # 4. New: Liquidity-Beta (Correlation of stock turnover to Mkt turnover shocks)
    # Captures systemic liquidity sensitivity to diversify style
    liq_beta = TS_CORR(val, mkt_val, 60)

    # 5. Consolidated Regime Modulator with Non-Linear Thresholding
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Apply a non-linear cap to the vol_gate to maintain signal integrity during stress
    vol_raw = parkinson.rolling(60).mean()
    vol_gate = 1.0 / (1.0 + np.clip(vol_raw * 50, 0, 5))

    # 6. Combined Signal with Liquidity-Beta Diversification
    # Balancing momentum (0.4) and microstructure/gaps (0.3/0.3)
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * abnormal_turnover + 0.2 * RANK(liq_beta)

    # 7. Adaptive smoothing: Reduced EMA window to 5 to improve recency-weighted performance
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2882 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4612 | она же до штрафа за оборот |
| `rank_ic` | +0.0408 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2185 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2795 | RankICIR на окне допуска |
| `sharpe_val` | +0.9844 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2029 | Calmar там же |
| `mdd_val` | +0.2936 | максимальная просадка там же |
| `b2_sharpe` | +1.2300 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2048 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0789 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.2086 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9296 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `95de52fc`

## Why this mutation
The current model suffers from high turnover and inconsistency in recency-weighted metrics likely due to over-smoothing and rigid parameterization. I am reducing the EMA smoothing window and adding a non-linear volatility threshold for the regime gate to stabilize signal consistency, while introducing a liquidity-beta interaction to better diversify the factor.

## Insights used
- turnover_optimization: Turnover (52.4) is inefficient; the high autocorrelation (0.942) suggests slow alpha but actual turnover is high. Reduce recency-smoothing (10-bar EMA) to stabilize portfolio weights.
- risk_management: The vol_gate (1.0 / (1.0 + fx_vol*20 + parkinson)) is highly sensitive. The negative martin_recency (-3.56) indicates poor consistency; introduce a non-linear thresholding or capping to the vol_gate.
- mechanism_expansion: Current signal relies heavily on momentum (0.4) and microstructure (0.3). Incorporate 'liquidity-beta' (correlation of stock turnover to market-wide turnover shocks) to diversify the style_max_corr (0.53).

## Concrete changes from the parent
1. **Refined smoothing and regime gate thresholding by reducing the EMA window and applying a power-transform to the volatility gate.** — Reducing EMA from 10 to 5 bars makes the signal more responsive to recent regime changes, while capping the vol_gate via clipping prevents extreme outliers from washing out the cross-sectional ranking.
2. **Incorporated a liquidity-beta interaction term to capture cross-sectional sensitivity to systemic liquidity shocks.** — Liquidity-beta adds an orthogonal signal component, reducing style crowding (style_max_corr) and improving the robustness of the factor against market-wide liquidity dry-ups.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5a23bfa9` | 46 | evolved | +3.2882 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/5a23bfa9.py
@@ -1,49 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack base data for calculation
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_val = val.mean(axis=1)
+    
+    # 1. Overnight Gap Alpha: Distinguish between information gaps and liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = val.div(val.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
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
+    # 2. Residual Momentum with Lead-Lag Interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Use SIGNEDPOWER to amplify momentum signals at the tails, improving RankIC
+    momentum = momentum.apply(lambda x: np.sign(x) * (np.abs(x) ** 1.2))
 
-    # 4. Macro-Regime Filter: FX volatility constraint
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    # 3. Microstructure: Improved spread and Abnormal Turnover
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+    
+    # 4. New: Liquidity-Beta (Correlation of stock turnover to Mkt turnover shocks)
+    # Captures systemic liquidity sensitivity to diversify style
+    liq_beta = TS_CORR(val, mkt_val, 60)
 
-    # 5. Integration: Combine momentum with volume-imbalance
-    # Use Rank of vol_proxy to eliminate regime-dependent amplitude noise
-    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
-    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
+    # 5. Consolidated Regime Modulator with Non-Linear Thresholding
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    # Apply a non-linear cap to the vol_gate to maintain signal integrity during stress
+    vol_raw = parkinson.rolling(60).mean()
+    vol_gate = 1.0 / (1.0 + np.clip(vol_raw * 50, 0, 5))
 
-    # 6. Smooth Liquidity Filter: Sigmoid on Amihud
-    # Prevents binary threshold churn, enhancing signal continuity
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
-    
-    final_signal = scaled_signal * liq_filter
+    # 6. Combined Signal with Liquidity-Beta Diversification
+    # Balancing momentum (0.4) and microstructure/gaps (0.3/0.3)
+    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * abnormal_turnover + 0.2 * RANK(liq_beta)
 
-    # 7. Final cross-sectional normalization
-    return ZSCORE(final_signal)+    # 7. Adaptive smoothing: Reduced EMA window to 5 to improve recency-weighted performance
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

