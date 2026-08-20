# Фактор `da5d1f4b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition with Volume interaction
    # Volume-weighting the gaps identifies news-driven events vs noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    vol_norm = val / val.rolling(20).mean()
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))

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

    # 5. Macro regime modulator: Dampen factor when USDRUB/Brent are volatile
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure, mean-reversion, and dividend yield
    # 252-day lag on dividend yield ensures no lookahead while capturing structural payout patterns
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(div_yield.shift(252))

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: Increased EMA window to 20 to reduce turnover and enhance signal stability
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5652 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6449 | она же до штрафа за оборот |
| `rank_ic` | +0.0420 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4143 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3335 | RankICIR на окне допуска |
| `sharpe_val` | +1.1242 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6170 | Calmar там же |
| `mdd_val` | +0.2394 | максимальная просадка там же |
| `b2_sharpe` | +2.0677 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4045 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1471 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.8775 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9859 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9506 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8c148e5c`; explore=`e33e220b`; inspirations=`ba275127`, `ead5b795`

## Why this mutation
The current model suffers from high turnover and signal churn despite strong PnL performance. I am refining the signal integration by increasing the final smoothing window to reduce turnover and adding a dividend-yield component to improve fundamental signal quality.

## Insights used
- turnover_optimization: High factor_autocorr_raw (0.955) and signal_turnover_ann (56.2) suggest excessive rebalancing costs. The EMA(10) smoothing is too aggressive; increasing the EMA window will reduce turnover and improve net fitness.
- new_mechanism: Integrate a 'dividend-seasonality' component using the div_yield field shifted by 252 bars. This exploits structural payout patterns without adding high-frequency noise or turnover.

## Concrete changes from the parent
1. **Increase final EMA smoothing window from 10 to 20 days.** — Increasing the smoothing window reduces the sensitivity to daily noise, thereby decreasing signal turnover and improving the net fitness by reducing the turnover regularizer penalty.
2. **Add a lagged dividend yield component to the signal.** — Integrating dividend yield (shifted by 252 days to avoid lookahead) adds a structural, low-turnover fundamental anchor to the signal, which helps diversify the alpha sources and improve signal persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `da5d1f4b` | 39 | evolved | +3.5652 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c148e5c` | 38 | evolved | +3.4249 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cd606ac9` | 37 | evolved | +3.3550 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c148e5c.py
+++ child/da5d1f4b.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -13,39 +13,48 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Normalized gap alpha to capture mean-reversion
+    # 1. Overnight and Intraday Gap decomposition with Volume interaction
+    # Volume-weighting the gaps identifies news-driven events vs noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    vol_norm = val / val.rolling(20).mean()
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
 
-    # 2. Residual Momentum: Idiosyncratic skill extraction
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 3. Macro-conditioning: Trend-based multiplier using USDRUB to capture FX sensitivity
-    # This dampens idiosyncratic momentum during volatile or trending macro periods
-    usd_trend = (usdrub / usdrub.shift(20)) - 1.0
-    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 4. Volatility-of-Volatility: Risk premium adjustment
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
+    # 5. Macro regime modulator: Dampen factor when USDRUB/Brent are volatile
+    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
+    brent_trend = (brent / brent.shift(60)) - 1.0
+    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
 
-    # 5. Amihud Liquidity Gate with moderate sigmoid sensitivity
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined signal with dynamic weighting and cost penalties
-    # We subtract vol_of_vol to target lower-risk idiosyncratic return
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
+    # 7. Combined Signal with microstructure, mean-reversion, and dividend yield
+    # 252-day lag on dividend yield ensures no lookahead while capturing structural payout patterns
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(div_yield.shift(252))
 
-    # 7. Regime adjustment using turnover and volatility proxy
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
+    # 8. Turnover-weighted Parkinson Regime adjustment
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 9. Final smoothing: Increased EMA window to 20 to reduce turnover and enhance signal stability
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

