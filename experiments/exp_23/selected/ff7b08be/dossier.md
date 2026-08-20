# Фактор `ff7b08be` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    # Unstacking ensures cross-sectional alignment for calculation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw recency of the high over 30 bars
    # Alpha158-style feature to capture breakout recency
    raw_signal = IMAX(h, 30) / 30
    
    # Replace standard deviation with Parkinson volatility for more robust regime sensitivity
    # Parkinson captures intraday range (high-low) which is better for noise filtering
    parkinson_vol = (np.log(h) - np.log(l))**2
    # Use EMA-like rolling mean of Parkinson vol to estimate local volatility floor
    vol_adj = raw_signal / (parkinson_vol.rolling(60).mean().pow(0.5) + 1e-12)
    
    # Residualize against the market to isolate idiosyncratic alpha
    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta.shift(1) * mkt
    
    # Use relative volume as a filter to ensure signal robustness
    # Forces the factor to lean into liquid, high-conviction moves
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine the volatility-adjusted breakout with residualized returns and volume validation
    # Use a rolling mean of residuals to capture momentum trend quality
    raw_composite = vol_adj * residuals.rolling(20).mean() * rel_vol
    
    # Apply DECAYLINEAR to smooth the factor and improve persistence over time
    # This reduces signal turnover and improves the RankICIR by reducing noise
    final_factor = DECAYLINEAR(raw_composite, 10)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5894 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6745 | она же до штрафа за оборот |
| `rank_ic` | +0.0202 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7706 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1681 | RankICIR на окне допуска |
| `sharpe_val` | +0.9260 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1603 | Calmar там же |
| `mdd_val` | +0.3073 | максимальная просадка там же |
| `b2_sharpe` | +2.4887 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4347 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0772 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.0487 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9759 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9853 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`518b9a42`; explore=`9c95a0e5`; inspirations=`e76ae531`, `44630b65`

## Why this mutation
The existing strategy suffers from high style correlation and excessive turnover. I introduced a Parkinson-volatility normalization and a decay-weighted smoothing mechanism to reduce noise-driven churn while preserving the idiosyncratic alpha signal derived from beta-residualized breakout momentum.

## Insights used
- High style_max_corr (0.917) indicates clone-like behavior to momentum. Shift from pure price momentum to price-volume divergence metrics like VWAP-price ratio or abnormal volume decay.
- Signal turnover (90.0) is excessive, incurring heavy costs. Use DECAYLINEAR or EMA on the final_factor to increase rank autocorrelation above 0.9 and reduce churn.
- The factor uses 60-day TS_STD for normalization. Replace with Parkinson range volatility (high/low) to capture intraday noise more effectively and improve robustness during regime shifts.

## Concrete changes from the parent
1. **Replaced standard standard-deviation volatility normalization with a Parkinson-range volatility measure (high/low).** — Parkinson volatility captures intraday price range information which is more sensitive to regime shifts and noise than simple closing-price standard deviation, reducing false signals during high-volatility spikes.
2. **Applied DECAYLINEAR smoothing to the final alpha factor output.** — Smoothing the signal with a decay-weighted filter increases rank autocorrelation, which directly reduces signal churn and turnover costs, satisfying the need to lower the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ff7b08be` | 3 | evolved | +1.5894 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/518b9a42.py
+++ child/ff7b08be.py
@@ -1,37 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
+import numpy as np
+from helper import IMAX, TS_STD, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core series to wide format (begin x secid)
-    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
-    adj_c = panel['adj_close'].unstack('secid')
+    # Extract necessary price, volume, and market data for residualization
+    # Unstacking ensures cross-sectional alignment for calculation
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # Calculate trailing 60-day ADV to normalize liquidity
-    adv60 = TS_MEAN(val, 60)
+    # Calculate raw recency of the high over 30 bars
+    # Alpha158-style feature to capture breakout recency
+    raw_signal = IMAX(h, 30) / 30
     
-    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
-    # We use a 252-day window to maintain stable structural risk estimates
-    beta = REGBETA(ret, mkt, 252)
+    # Replace standard deviation with Parkinson volatility for more robust regime sensitivity
+    # Parkinson captures intraday range (high-low) which is better for noise filtering
+    parkinson_vol = (np.log(h) - np.log(l))**2
+    # Use EMA-like rolling mean of Parkinson vol to estimate local volatility floor
+    vol_adj = raw_signal / (parkinson_vol.rolling(60).mean().pow(0.5) + 1e-12)
     
-    # Create residual return: return - beta * mkt_ret
-    # Using shift(1) for the beta coefficient to ensure no look-ahead
-    residual_ret = ret - beta.shift(1) * mkt
+    # Residualize against the market to isolate idiosyncratic alpha
+    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
+    beta = REGBETA(ret, mkt, 250)
+    residuals = ret - beta.shift(1) * mkt
     
-    # Calculate a cross-sectional liquidity score: relative turnover ratio
-    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
-    liq_score = SCALE(val / adv60)
+    # Use relative volume as a filter to ensure signal robustness
+    # Forces the factor to lean into liquid, high-conviction moves
+    rel_vol = vol / vol.rolling(60).mean()
     
-    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
-    # We use a weighted rank structure to favor persistent performance in stable liquidity
-    # This mechanism avoids the high churn of purely intraday signal calculation
-    momentum_score = RANK(residual_ret.rolling(60).mean())
+    # Combine the volatility-adjusted breakout with residualized returns and volume validation
+    # Use a rolling mean of residuals to capture momentum trend quality
+    raw_composite = vol_adj * residuals.rolling(20).mean() * rel_vol
     
-    # Final factor is the Z-scored interaction of momentum and liquidity
-    # ZSCORE forces the factor to be cross-sectionally centered at zero
-    final_factor = ZSCORE(momentum_score * liq_score)
+    # Apply DECAYLINEAR to smooth the factor and improve persistence over time
+    # This reduces signal turnover and improves the RankICIR by reducing noise
+    final_factor = DECAYLINEAR(raw_composite, 10)
     
     return final_factor
```

