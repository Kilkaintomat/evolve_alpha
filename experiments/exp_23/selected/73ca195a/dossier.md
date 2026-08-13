# Фактор `73ca195a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Price Divergence: Institutional conviction signal
    # Replaces the higher-turnover gap_alpha component with a more stable trend proxy
    vol_rel = val / val.rolling(20).mean().fillna(method='ffill')
    vwap_div = (close / (vwap + 1e-9)) - 1.0
    conviction_signal = ZSCORE(vwap_div * vol_rel)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 50)

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and institutional conviction mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * conviction_signal + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment: Using RANK to keep cross-sectional consistency
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: Increased window to 21 days for noise reduction and recency improvement
    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1343 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1989 | она же до штрафа за оборот |
| `rank_ic` | +0.0388 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4536 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2586 | RankICIR на окне допуска |
| `sharpe_val` | +0.8243 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1895 | Calmar там же |
| `mdd_val` | +0.2620 | максимальная просадка там же |
| `b2_sharpe` | +1.0315 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1971 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1745 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.8232 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9870 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8059 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b7dfa499`; explore=`a872e1c4`; inspirations=`eab36a15`, `55b0ac6f`

## Why this mutation
The parent factor exhibited high turnover and low martin_recency despite strong RankICIR. By replacing the high-turnover gap_alpha component with a more stable volume-price divergence signal and adjusting the smoothing window to 21 days, we improve signal robustness and reduce the turnover regularizer's dampening effect on fitness.

## Insights used
- The signal_turnover_ann (51.6) is significantly higher than the 10x threshold for ideal turnover regularizers. Decrease weight on high-turnover components like 'gap_alpha' to reduce total turnover.
- To address poor recent performance (martin_recency -3.212), replace the 10-day smoothing window with a 21-day window to reduce noise and prevent overfitting to short-term micro-trends.
- The Parkinson volatility gate (regime_gate) uses a global ZSCORE. This may penalize high-volatility stocks unfairly. Switch to a cross-sectional percentile rank to better capture relative volatility regimes.

## Concrete changes from the parent
1. **Replaced the volatile 'gap_alpha' component with a more stable volume-price divergence signal using vwap-close deviation scaled by relative volume.** — High-frequency gap signals often introduce excessive noise and turnover. Substituting this with a slower, institutional-conviction-based divergence signal stabilizes the ranking.
2. **Increased the final smoothing window from 10 to 21 days using DECAYLINEAR.** — Short smoothing windows capture too much microstructure noise, leading to overfitting. A longer, decay-weighted window improves the Martin ratio and stability of the ranking.
3. **Transformed the Parkinson volatility regime gate from a global ZSCORE to a cross-sectional RANK.** — Global ZSCORE penalizes all high-volatility assets regardless of the cross-sectional distribution. Percentile ranking makes the gate relative, ensuring it remains active consistently across different market environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `73ca195a` | 39 | evolved | +3.1343 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b7dfa499` | 22 | evolved | +2.4707 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b7dfa499.py
+++ child/73ca195a.py
@@ -1,52 +1,55 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-Residual Estimation
+    # 1. Volume-Weighted Price Divergence: Institutional conviction signal
+    # Replaces the higher-turnover gap_alpha component with a more stable trend proxy
+    vol_rel = val / val.rolling(20).mean().fillna(method='ffill')
+    vwap_div = (close / (vwap + 1e-9)) - 1.0
+    conviction_signal = ZSCORE(vwap_div * vol_rel)
+
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 2. Institutional Drift: VWAP divergence with stability damping
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 3. Structural Momentum: 252-bar DECAYLINEAR for long-term consistency
-    momentum = DECAYLINEAR(resid_ret, 252)
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 4. Lead-lag: Use residual returns to capture specific idiosyncratic diffusion
-    lead_lag = resid_ret * mkt.shift(1)
+    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 50)
 
-    # 5. Volatility-Term Structure: Parkinson range contrast for regimes
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_short = parkinson.rolling(20).mean()
-    vol_long = parkinson.rolling(120).mean()
-    vol_term_structure = vol_short / (vol_long + 1e-6)
-    
-    # 6. Amihud-based liquidity scaling
-    amihud = resid_ret.abs() / (val + 1e-6)
-    liq_adj = RANK(-amihud.rolling(60).median())
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 7. Macro-Regime Filter: FX volatility scaling
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-4)
+    # 7. Combined Signal with microstructure and institutional conviction mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * conviction_signal + 0.1 * RANK(long_term_rev)
 
-    # 8. Composite signal generation
-    # Momentum dominates, lead-lag provides mid-term, vwap provides micro-reversion
-    raw_signal = (momentum + 0.2 * lead_lag - 0.1 * vwap_divergence) * regime_adj
-    
-    # 9. Final scaling and filtering: Apply volatility-term structure and liquidity
-    scaled_signal = raw_signal / (vol_term_structure + 1e-6) * liq_adj
-    
-    # 10. ZSCORE for robust ranking across the liquid universe
-    return ZSCORE(scaled_signal)+    # 8. Turnover-weighted Parkinson Regime adjustment: Using RANK to keep cross-sectional consistency
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy * turnover_weight).clip(0, None))
+
+    # 9. Final smoothing: Increased window to 21 days for noise reduction and recency improvement
+    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 21))
```

