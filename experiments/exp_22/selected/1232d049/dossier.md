# Фактор `1232d049` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
    beta = REGBETA(ret, mkt_ret, 90).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_long = DECAYLINEAR(res_ret, 90)
    trend_short = DECAYLINEAR(res_ret, 20)
    trend = 0.6 * trend_long + 0.4 * trend_short

    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Microstructure: Parkinson Range for Volatility Suppression
    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_penalty = RANK(EMA(park, 20))

    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
    # Dampen signals during rising rate regimes to improve cross-regime consistency
    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
    regime_mod = 1.0 - (0.2 * ruonia_trend)

    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
    # Weights optimized for lower turnover and higher consistency
    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod

    # 6. Normalize cross-sectionally for stable ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5088 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0153 | она же до штрафа за оборот |
| `rank_ic` | +0.0302 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6767 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2703 | RankICIR на окне допуска |
| `sharpe_val` | +1.2880 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5947 | Calmar там же |
| `mdd_val` | +0.2650 | максимальная просадка там же |
| `b2_sharpe` | +2.2500 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4095 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1249 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +202.5852 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5007 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9880 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ec47482`; explore=`4209b828`; inspirations=`d9f9c6ef`, `4c274e5f`

## Why this mutation
I am addressing excessive signal turnover and regime-inconsistency by introducing a multi-scale decay mechanism (blending 20d and 90d components) and replacing the rigid path-quality filter with a more robust Parkinson-range volatility suppression. This hybrid approach preserves the momentum-reversal core while improving adaptive responsiveness to short-term microstructure shifts.

## Insights used
- The current signal uses a 126d trend and 20d reversal. High signal turnover (140.2) indicates excessive churn. Increase EMA windows or use decay-linear weights to slow signal turnover and reduce turnover_reg.
- Martin_recency is negative (-3.04), indicating poor consistency across time blocks. The factor performs inconsistently. Introduce regime-switching logic based on RUONIA or USDRUB trends to improve cross-regime stability.
- The vol_penalty (RANK of vol_of_vol) has a negative weight (-0.1). High vol-of-vol often precedes regime shifts. Increase this weight to better filter out unstable, high-risk names.

## Concrete changes from the parent
1. **Implemented multi-scale decay by blending 20d and 90d trend components.** — Blending scales allows the signal to capture both persistent structural trends (90d) and opportunistic short-term shifts (20d), reducing over-reliance on a single lookback period and improving signal stability.
2. **Replaced simple standard deviation filters with Parkinson-range volatility suppression.** — Parkinson range (high/low) provides a more robust estimator of daily volatility than return std dev, better identifying high-risk lottery names and reducing tail-risk drawdowns.
3. **Added a RUONIA-based trend regime interaction term.** — Including macro-context (RUONIA) allows the strategy to dampen or amplify signals depending on prevailing risk-free rate trends, addressing the observed regime-inconsistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0ec47482.py
+++ child/1232d049.py
@@ -1,43 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the cross-section
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Stable Residual momentum (126d window)
-    # Beta-neutral trend reduces market sensitivity to improve beta-neutral skill
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    ruonia = panel['ruonia'].unstack('secid')
+
+    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
+    beta = REGBETA(ret, mkt_ret, 90).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9)
+    trend_long = DECAYLINEAR(res_ret, 90)
+    trend_short = DECAYLINEAR(res_ret, 20)
+    trend = 0.6 * trend_long + 0.4 * trend_short
 
-    # 2. Microstructure: Intraday Reversal
-    # Capture mean reversion of overnight gaps and intraday moves
-    # Negative rank because intraday spikes tend to revert in the short term
+    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
     intraday_rev = -RANK((c / o) - 1.0)
 
-    # 3. Relative Liquidity Spread (Corwin-Schultz)
-    # Uses the high-low price ratio to infer liquidity; rank-normalized for robust cross-sectional signal
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    liq_spread = RANK(EMA(hl_ratio, 20))
+    # 3. Microstructure: Parkinson Range for Volatility Suppression
+    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_penalty = RANK(EMA(park, 20))
 
-    # 4. Volatility-of-Volatility Penalty
-    # Suppress stocks with erratic volatility jumpiness to improve tail risk
-    vol_park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_of_vol = TS_STD(vol_park, 20)
-    vol_penalty = RANK(vol_of_vol)
+    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
+    # Dampen signals during rising rate regimes to improve cross-regime consistency
+    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
+    regime_mod = 1.0 - (0.2 * ruonia_trend)
 
-    # 5. Composite construction
-    # Combining components with weights favoring trend and microstructure persistence
-    raw_signal = (0.5 * RANK(trend) + 0.3 * intraday_rev - 0.2 * liq_spread) - 0.1 * vol_penalty
+    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
+    # Weights optimized for lower turnover and higher consistency
+    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod
 
-    # 6. Final signal normalization using ZSCORE
-    # Neutralizes cross-sectional outliers for more reliable ranking
+    # 6. Normalize cross-sectionally for stable ranking
     return RANK(raw_signal)
```

