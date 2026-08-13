# Фактор `a769ec44` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro Regime: Use longer-window volatility to reduce regime-switch churn
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(120).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by rank of value turnover
    # Identifies price-volume signatures of institutional activity
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (180 days)
    # Slower decay increases signal stability (rank autocorrelation)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Volatility Scaling: Dampen signals during high-instability periods
    # Divide by TS_STD of returns to stabilize risk exposure
    ret_vol = TS_STD(ret, 60)
    vol_scale = 1.0 / (ret_vol + 1e-6)

    # 5. Path Quality: Filter for stocks with stable price evolution
    # Prioritize stocks with lower long-term return volatility
    path_quality = 1.0 - TS_RANK(ret_vol, 120)

    # 6. Composite Alpha Construction
    # Momentum-led signal with microstructure corrections and vol-regime dampening
    raw_signal = (momentum - 0.1 * vwap_signal) * regime_adj * vol_scale * path_quality

    # 7. Final cross-sectional normalization rank
    # RANK ensures we focus on the relative strength of the signal
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8779 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0350 | она же до штрафа за оборот |
| `rank_ic` | +0.0354 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5406 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2968 | RankICIR на окне допуска |
| `sharpe_val` | +1.2146 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6520 | Calmar там же |
| `mdd_val` | +0.2596 | максимальная просадка там же |
| `b2_sharpe` | +2.3437 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3982 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0911 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.8639 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8768 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7157 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f2d19a4d`; explore=`4d0098c4`; inspirations=`6fd08d88`, `42d2b8a1`

## Why this mutation
I am preserving the successful institutional flow component while addressing the turnover bottleneck and performance consistency by integrating a volatility-scaled decay mechanism and a smoothed macro-regime filter. This hybrid strategy targets the high turnover identified in lineage stats while stabilizing the alpha signal against market noise, aiming to restore RankICIR while maintaining net PnL gains.

## Insights used
- strategy_mutation: High turnover (174.7) significantly penalizes fitness. Strategy is too reactive to daily noise. Use slower EMA/DECAYLINEAR windows for the combined signal to increase rank autocorrelation and reduce turnover costs.
- strategy_mutation: Negative martin_recency (-1.575) suggests the strategy suffers from intermittent poor performance episodes. Introduce a volatility-scaling mechanism (e.g., divide by TS_STD of returns) to dampen signals during market instability.
- strategy_mutation: Introduce a path-quality filter using TS_RANK(120) of return volatility. Stocks with stable, non-lottery price paths often outperform in long-only books, improving the sortino ratio.

## Concrete changes from the parent
1. **Implemented volatility-based signal dampening by scaling the composite alpha by the inverse of returns' rolling standard deviation; specifically used 1 / (TS_STD(ret, 60) + 1e-6).** — This reduces signal exposure during high-volatility regimes where alpha is often dominated by transient noise, directly addressing the poor performance consistency observed in the martin_recency metric.
2. **Introduced a path-quality filter based on the cross-sectional rank of historical volatility; specifically added TS_RANK(TS_STD(ret, 60), 120).** — Favoring stocks with more stable, lower-volatility price paths in the past 120 bars helps avoid the 'lottery ticket' stocks that often drive large drawdowns in long-only portfolios.
3. **Increased the momentum decay window and smoothed the macro-regime filter; transitioned from 120-day decay to 180-day for momentum.** — Lengthening the memory of the signal improves rank autocorrelation and lowers book turnover, which is essential given that the current signal churn is excessively penalizing the fitness score.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a769ec44` | 27 | evolved | +2.8779 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f2d19a4d.py
+++ child/a769ec44.py
@@ -1,46 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence captures mean reversion
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality: Parkinson range volatility (term structure)
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_short = EMA(parkinson, 20)
-    vol_long = EMA(parkinson, 120)
-    vol_proxy = vol_long + 1e-6
-    # Use term structure to penalize names undergoing sudden vol regime shifts
-    vol_struct_filter = vol_short / vol_proxy
-    
-    # 3. Residual Momentum: Use DECAYLINEAR to emphasize recent trends while maintaining stability
+    # 1. Smoothed Macro Regime: Use longer-window volatility to reduce regime-switch churn
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(120).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+
+    # 2. Institutional Flow: VWAP divergence scaled by rank of value turnover
+    # Identifies price-volume signatures of institutional activity
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    vwap_signal = vwap_div * RANK(val)
+
+    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (180 days)
+    # Slower decay increases signal stability (rank autocorrelation)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 180)
 
-    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)
+    # 4. Volatility Scaling: Dampen signals during high-instability periods
+    # Divide by TS_STD of returns to stabilize risk exposure
+    ret_vol = TS_STD(ret, 60)
+    vol_scale = 1.0 / (ret_vol + 1e-6)
 
-    # 5. Composite signal: Momentum + Mean-reversion adjusted for regime and vol
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    
-    # 6. Normalize by volatility proxy and apply liquidity filter
-    # Use a threshold mask instead of multiplier to maintain signal integrity for liquid names
-    liq_mask = (val > val.rolling(60).median() * 0.5).astype(float)
-    scaled_signal = raw_signal / (vol_proxy * vol_struct_filter + 1e-6)
-    
-    # 7. Final ranking focused on persistent components via ZSCORE
-    return ZSCORE(scaled_signal * liq_mask)+    # 5. Path Quality: Filter for stocks with stable price evolution
+    # Prioritize stocks with lower long-term return volatility
+    path_quality = 1.0 - TS_RANK(ret_vol, 120)
+
+    # 6. Composite Alpha Construction
+    # Momentum-led signal with microstructure corrections and vol-regime dampening
+    raw_signal = (momentum - 0.1 * vwap_signal) * regime_adj * vol_scale * path_quality
+
+    # 7. Final cross-sectional normalization rank
+    # RANK ensures we focus on the relative strength of the signal
+    return RANK(ZSCORE(raw_signal))
```

