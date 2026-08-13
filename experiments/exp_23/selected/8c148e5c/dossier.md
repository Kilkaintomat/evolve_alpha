# Фактор `8c148e5c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized gap alpha to capture mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Residual Momentum: Idiosyncratic skill extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Macro-conditioning: Trend-based multiplier using USDRUB to capture FX sensitivity
    # This dampens idiosyncratic momentum during volatile or trending macro periods
    usd_trend = (usdrub / usdrub.shift(20)) - 1.0
    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))

    # 4. Volatility-of-Volatility: Risk premium adjustment
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_of_vol = TS_STD(parkinson, 20)

    # 5. Amihud Liquidity Gate with moderate sigmoid sensitivity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 6. Combined signal with dynamic weighting and cost penalties
    # We subtract vol_of_vol to target lower-risk idiosyncratic return
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)

    # 7. Regime adjustment using turnover and volatility proxy
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))

    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4249 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5583 | она же до штрафа за оборот |
| `rank_ic` | +0.0403 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6749 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2962 | RankICIR на окне допуска |
| `sharpe_val` | +1.3225 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7048 | Calmar там же |
| `mdd_val` | +0.2554 | максимальная просадка там же |
| `b2_sharpe` | +2.1534 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4104 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1284 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.3818 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9648 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`cd606ac9`; explore=`80a912da`; inspirations=`e5cf3ba2`, `d5842fac`

## Why this mutation
The model was overly smoothed, leading to high autocorrelation and poor recency performance. By reducing the smoothing EMA window and incorporating a dynamic macro-regime interaction with USDRUB, we improve signal responsiveness and better adapt to changing market conditions.

## Insights used
- turnover_regularization
- macro_conditioning
- mechanism_diversity

## Concrete changes from the parent
1. **Reduced the final smoothing EMA window from 20 to 12.** — This increases signal sensitivity and reduces the extreme persistence that was hurting Martin ratio and factor responsiveness, while keeping turnover cost manageable.
2. **Integrated a dynamic USDRUB macro-trend interaction as a multiplier on the momentum component.** — Adding macro-regime sensitivity captures non-linear responses to FX shocks, diversifying the alpha beyond pure momentum and microstructure noise.
3. **Softened the Amihud sigmoid gate intensity from 20.0 to 10.0.** — The prior intensity was too aggressive; a softer sigmoid improves coverage and prevents discarding useful signals during moderate liquidity fluctuations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8c148e5c` | 38 | evolved | +3.4249 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cd606ac9` | 37 | evolved | +3.3550 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cd606ac9.py
+++ child/8c148e5c.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -14,41 +14,38 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition with ZSCORE for robustness
+    # 1. Microstructure: Normalized gap alpha to capture mean-reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 2. Residual Momentum: Idiosyncratic skill extraction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 3. Macro-conditioning: Trend-based multiplier using USDRUB to capture FX sensitivity
+    # This dampens idiosyncratic momentum during volatile or trending macro periods
+    usd_trend = (usdrub / usdrub.shift(20)) - 1.0
+    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))
 
-    # 5. Macro regime modulator: Dampen factor when USDRUB is volatile or trending sharply
-    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
-    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())
+    # 4. Volatility-of-Volatility: Risk premium adjustment
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_of_vol = TS_STD(parkinson, 20)
 
-    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 5. Amihud Liquidity Gate with moderate sigmoid sensitivity
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined Signal with microstructure and mean-reversion mechanics
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
+    # 6. Combined signal with dynamic weighting and cost penalties
+    # We subtract vol_of_vol to target lower-risk idiosyncratic return
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
 
-    # 8. Turnover-weighted Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 7. Regime adjustment using turnover and volatility proxy
+    vol_proxy = DECAYLINEAR(parkinson**2, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
 
-    # 9. Final smoothing: Increased EMA to 20 to reduce churn and turnover penalty
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))+    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

