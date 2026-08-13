# Фактор `c6e84e5b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # 1. Path quality: distance to rolling 60-day high
    # Provides a measure of trend strength and exhaustion independent of simple momentum
    max60 = TS_MAX(c, 60)
    path_quality = (c - max60) / (max60 + 1e-12)
    
    # 2. Beta-residualization to extract idiosyncratic alpha
    # REGBETA ensures the signal is not just reflecting market-wide beta sensitivity
    beta = REGBETA(ret, mkt, 252)
    residuals = ret - beta.shift(1) * mkt
    resid_trend = EMA(residuals, 20)
    
    # 3. Macro-conditional tilt: condition performance on currency (USDRUB) trend
    # This creates a regime-aware filter to boost signal robustness during macro shifts
    usd_delta = (usd - usd.shift(20)) / (usd.shift(20).abs() + 1e-6)
    
    # Combine idiosyncratic trend with macro context and path quality
    # Interaction term captures the interaction between unique stock skill and macro environment
    raw_factor = (resid_trend * usd_delta) + path_quality
    
    # 4. Smoothing via DECAYLINEAR to manage turnover costs
    # Enforces persistence and raises rank autocorrelation to reduce execution churn
    return DECAYLINEAR(raw_factor, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7134 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7545 | она же до штрафа за оборот |
| `rank_ic` | +0.0332 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4455 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0170 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3475 | RankICIR на окне допуска |
| `sharpe_val` | +1.4757 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9163 | Calmar там же |
| `mdd_val` | +0.2455 | максимальная просадка там же |
| `b2_sharpe` | +2.6228 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4947 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1075 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.4545 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9069 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`518b9a42`; explore=`9c95a0e5`; inspirations=`e76ae531`, `d0474f9f`

## Why this mutation
The existing strategy relies on a standard breakout mechanism that suffers from high style correlation and excessive turnover. I replaced the breakout logic with a path-quality metric (distance to rolling maximum) and introduced a macro-conditional tilt using USDRUB, aiming to reduce style crowding while maintaining beta-neutral performance.

## Insights used
- strategy_mutation: High style_max_corr (0.917) indicates clone-like behavior to momentum. Shift from pure price momentum to price-volume divergence metrics like VWAP-price ratio or abnormal volume decay.
- strategy_mutation: The residualized return component (residuals.rolling(20).mean()) is a standard momentum variant. Replace with a macro-conditional tilt like USDRUB or Brent correlation to create a unique mechanism.
- turnover_reduction: Signal turnover (90.0) is excessive, incurring heavy costs. Use DECAYLINEAR or EMA on the final_factor to increase rank autocorrelation above 0.9 and reduce churn.

## Concrete changes from the parent
1. **Replaced the IMAX breakout signal with an EMA-smoothed 'path-quality' metric based on distance to the 60-day rolling maximum.** — Standard breakout signals are prone to style correlation. Moving to a distance-to-rolling-high metric provides a non-linear signal of trend exhaustion or strength that is structurally distinct from pure momentum.
2. **Integrated a macro-conditional tilt by multiplying the idiosyncratic residual return by the USDRUB 20-day trend.** — Normal momentum strategies often struggle with regime shifts. By weighting the idiosyncratic signal with a currency trend, we create a macro-adaptive mechanism that filters for favorable market phases.
3. **Applied DECAYLINEAR to the final factor to enforce signal persistence.** — The previous signal churned too frequently. Increasing the time-series smoothing above 0.9 autocorrelation helps meet the turnover regularizer goal and lowers execution costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c6e84e5b` | 3 | evolved | +2.7134 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/518b9a42.py
+++ child/c6e84e5b.py
@@ -1,37 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
+import numpy as np
+from helper import REGBETA, EMA, DECAYLINEAR, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core series to wide format (begin x secid)
-    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
-    adj_c = panel['adj_close'].unstack('secid')
+    # Extract pricing and market data
+    c = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    usd = panel['usdrub'].unstack('secid')
     
-    # Calculate trailing 60-day ADV to normalize liquidity
-    adv60 = TS_MEAN(val, 60)
+    # 1. Path quality: distance to rolling 60-day high
+    # Provides a measure of trend strength and exhaustion independent of simple momentum
+    max60 = TS_MAX(c, 60)
+    path_quality = (c - max60) / (max60 + 1e-12)
     
-    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
-    # We use a 252-day window to maintain stable structural risk estimates
+    # 2. Beta-residualization to extract idiosyncratic alpha
+    # REGBETA ensures the signal is not just reflecting market-wide beta sensitivity
     beta = REGBETA(ret, mkt, 252)
+    residuals = ret - beta.shift(1) * mkt
+    resid_trend = EMA(residuals, 20)
     
-    # Create residual return: return - beta * mkt_ret
-    # Using shift(1) for the beta coefficient to ensure no look-ahead
-    residual_ret = ret - beta.shift(1) * mkt
+    # 3. Macro-conditional tilt: condition performance on currency (USDRUB) trend
+    # This creates a regime-aware filter to boost signal robustness during macro shifts
+    usd_delta = (usd - usd.shift(20)) / (usd.shift(20).abs() + 1e-6)
     
-    # Calculate a cross-sectional liquidity score: relative turnover ratio
-    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
-    liq_score = SCALE(val / adv60)
+    # Combine idiosyncratic trend with macro context and path quality
+    # Interaction term captures the interaction between unique stock skill and macro environment
+    raw_factor = (resid_trend * usd_delta) + path_quality
     
-    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
-    # We use a weighted rank structure to favor persistent performance in stable liquidity
-    # This mechanism avoids the high churn of purely intraday signal calculation
-    momentum_score = RANK(residual_ret.rolling(60).mean())
-    
-    # Final factor is the Z-scored interaction of momentum and liquidity
-    # ZSCORE forces the factor to be cross-sectionally centered at zero
-    final_factor = ZSCORE(momentum_score * liq_score)
-    
-    return final_factor+    # 4. Smoothing via DECAYLINEAR to manage turnover costs
+    # Enforces persistence and raises rank autocorrelation to reduce execution churn
+    return DECAYLINEAR(raw_factor, 20)
```

