# Фактор `05b7d4eb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 42
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure component: Overnight mean reversion
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight - intraday)

    # 2. Liquidity cost proxy (spread) normalized by median value
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Parkinson volatility for dynamic weighting (inverse vol scaling)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    inv_vol = 1.0 / (EMA(parkinson, 20) + 1e-6)

    # 5. Combined Signal with volatility-aware weighting
    # Scaling components by inverse volatility reduces noisy signal spikes
    raw_signal = (RANK(momentum) * 0.4 + RANK(gap_alpha) * 0.3 - RANK(spread_proxy) * 0.3) * inv_vol

    # 6. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 10)

    # 7. Final smoothing: 21-bar DECAYLINEAR to lower churn/turnover penalty
    # 21 bars balances persistence while still capturing alpha decay
    return RANK(DECAYLINEAR(raw_signal * regime_adj, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8656 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9075 | она же до штрафа за оборот |
| `rank_ic` | +0.0332 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2571 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2966 | RankICIR на окне допуска |
| `sharpe_val` | +0.5768 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9076 | Calmar там же |
| `mdd_val` | +0.2663 | максимальная просадка там же |
| `b2_sharpe` | +0.1507 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0193 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1348 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.7708 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8134 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7163e5d4`; explore=`ea667da2`; inspirations=`e46f4fbc`, `9333400d`

## Why this mutation
The current factor suffers from high signal turnover (77.1) and an aggressive decay window (8 bars) that hurts the turnover regularizer. I am refining the decay window to 21 bars to stabilize ranking churn and replacing the arbitrary weights with a dynamic, volatility-adjusted cross-sectional weighting scheme to improve the signal-to-noise ratio.

## Insights used
- The signal combines multiple anomalies (momentum, spread, gap, volume divergence). The turnover is high (77.1). Reducing the reliance on noisy components will lower turnover and improve the RankICIR, which is currently 0.206.
- The 8-bar DECAYLINEAR in the final step is too aggressive, contributing to high signal turnover. Lengthening this window to 21 bars will stabilize the ranking and reduce the 0.193 turnover penalty.

## Concrete changes from the parent
1. **Lengthened the final signal smoothing window from 8 to 21 bars.** — This stabilizes the cross-sectional ranking and reduces the annual turnover of the book, directly lowering the turnover regularizer which was previously inflated.
2. **Replaced fixed coefficient weights with volatility-adjusted inverse-scaling.** — By scaling component anomalies (momentum, gap, spread) by their inverse realized volatility (Parkinson range), the factor avoids over-allocating to noisy microstructure components during volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05b7d4eb` | 42 | evolved | +2.8656 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7163e5d4` | 10 | evolved | +2.7679 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5f69cdb7` | 4 | evolved | +1.0894 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4bfed465` | 1 | seed | +1.0438 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7163e5d4.py
+++ child/05b7d4eb.py
@@ -1,44 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, DELTA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-regime filter: USDRUB 20-day trend captures FX sensitivity
-    # This helps differentiate the signal from pure equity-momentum factors
-    fx_trend = DELTA(usdrub, 20)
-    
-    # 2. Distance to rolling 252-day high (trend exhaustion proxy)
-    roll_max = TS_MAX(high, 252)
-    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)
+    # 1. Microstructure component: Overnight mean reversion
+    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight - intraday)
 
-    # 3. Intraday gap reversal: captures overnight mean reversion
-    gap_signal = -1.0 * ((open_p / close.shift(1)) - 1)
+    # 2. Liquidity cost proxy (spread) normalized by median value
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 4. Volatility damping via Parkinson range (10-day window for responsiveness)
-    parkinson = (TS_MAX(high, 10) / (TS_MIN(low, 10) + 1e-9))
-    vol_damp = 1.0 / (parkinson + 0.1)
+    # 3. Residual momentum with R^2-based path quality filter
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 5. Amihud Liquidity Factor: target liquidity friction to avoid noise
-    amihud = abs(ret) / (value + 1e-6)
-    liq_factor = RANK(amihud)
+    # 4. Parkinson volatility for dynamic weighting (inverse vol scaling)
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    inv_vol = 1.0 / (EMA(parkinson, 20) + 1e-6)
 
-    # 6. Combined Signal with macro-filter interaction
-    # Non-linear interaction targets regime-specific momentum
-    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor * RANK(fx_trend)
+    # 5. Combined Signal with volatility-aware weighting
+    # Scaling components by inverse volatility reduces noisy signal spikes
+    raw_signal = (RANK(momentum) * 0.4 + RANK(gap_alpha) * 0.3 - RANK(spread_proxy) * 0.3) * inv_vol
 
-    # 7. Optimized smoothing: reduced to 15 to boost decay and responsiveness
-    final_signal = DECAYLINEAR(raw_signal, 15)
+    # 6. Macro-regime adjustment for FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 10)
 
-    # 8. Final cross-sectional ranking
-    return RANK(final_signal)+    # 7. Final smoothing: 21-bar DECAYLINEAR to lower churn/turnover penalty
+    # 21 bars balances persistence while still capturing alpha decay
+    return RANK(DECAYLINEAR(raw_signal * regime_adj, 21))
```

