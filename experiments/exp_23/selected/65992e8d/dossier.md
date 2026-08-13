# Фактор `65992e8d` — эксперимент exp_23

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
from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # Calculate residual return to isolate idiosyncratic alpha
    # 252-day window provides stable structural risk estimate
    beta = REGBETA(ret, mkt, 252)
    residual_ret = ret - beta.shift(1) * mkt
    momentum_score = residual_ret.rolling(60).mean()

    # Calculate Parkinson volatility to estimate price range intensity
    # Using natural logs of High/Low to stabilize the proxy
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 30)

    # Liquidity score using relative turnover ratio
    adv60 = TS_MEAN(val, 60)
    liq_score = SCALE(val / (adv60 + 1e-9))

    # Combine momentum and liquidity, modulated by inverse Parkinson volatility
    # This weights signals based on risk-adjusted trend persistence
    raw_signal = (RANK(momentum_score) * liq_score) / (vol_smooth + 1e-9)

    # Apply multi-stage smoothing to improve rank autocorrelation
    # DECAYLINEAR effectively reduces churn while maintaining signal strength
    final_factor = RANK(DECAYLINEAR(raw_signal, 20))

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8412 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8886 | она же до штрафа за оборот |
| `rank_ic` | +0.0347 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4950 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3228 | RankICIR на окне допуска |
| `sharpe_val` | +0.8647 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2895 | Calmar там же |
| `mdd_val` | +0.2373 | максимальная просадка там же |
| `b2_sharpe` | +1.9655 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3785 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1552 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.9579 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9943 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9899 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e76ae531`; explore=`518b9a42`; inspirations=`1d3dfb05`, `95b02dd8`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to simple Z-scored momentum-liquidity interaction. I am introducing a volatility-weighting mechanism (Parkinson vol) and non-linear signal smoothing to reduce turnover and differentiate from standard price-only momentum, effectively addressing the identified Martin ratio and turnover rigidities.

## Insights used
- The factor has a high style_max_corr (0.940), indicating it is essentially a momentum/reversal clone.
- Signal turnover (31.4) is significantly higher than the target for slow-churn signals (<10).
- The Parkinson volatility (vol_smooth) is calculated but unused in the final signal.

## Concrete changes from the parent
1. **Modulated momentum signal by inverse Parkinson volatility to dampen noise in high-volatility regimes.** — Volatility-weighting prevents the factor from over-allocating into unstable stocks, stabilizing the Ranking and improving the Martin ratio.
2. **Replaced linear smoothing with a multi-stage decay and rank-based filter.** — Applying rank-based filtering to the final signal reduces sensitivity to outliers, lowering turnover costs and improving the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `65992e8d` | 3 | evolved | +2.8412 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e76ae531` | 2 | evolved | +1.7992 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e76ae531.py
+++ child/65992e8d.py
@@ -1,31 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_MAX, TS_MIN, DECAYLINEAR, EMA
+from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for signal construction
+    # Extract core pricing and volume data
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    
-    # Calculate intraday gap: (Open_t - Close_t-1) / Close_t-1
-    #Captures overnight information leakage independent of intraday price action
-    prev_close = c.shift(1)
-    gap = (o - prev_close) / prev_close
-    
-    # Calculate Parkinson volatility proxy as a dynamic volatility filter
-    # High/Low range is a more robust volatility measure than simple channel width
+
+    # Calculate residual return to isolate idiosyncratic alpha
+    # 252-day window provides stable structural risk estimate
+    beta = REGBETA(ret, mkt, 252)
+    residual_ret = ret - beta.shift(1) * mkt
+    momentum_score = residual_ret.rolling(60).mean()
+
+    # Calculate Parkinson volatility to estimate price range intensity
+    # Using natural logs of High/Low to stabilize the proxy
     parkinson_vol = (np.log(h) - np.log(l))**2
     vol_smooth = EMA(parkinson_vol, 30)
-    
-    # RSV logic: where close sits in the 30-bar channel, normalized by volatility
-    # This hybridizes channel position with volatility-adjusted price action
-    channel = TS_MAX(h, 30) - TS_MIN(l, 30) + 1e-12
-    rsv = (c - TS_MIN(l, 30)) / channel
-    
-    # Combine gap and rsv signals, then smooth with DECAYLINEAR to reduce churn
-    # DECAYLINEAR helps enforce persistence in the signal, improving rank autocorrelation
-    raw_signal = rsv + (gap * 0.5)
-    return DECAYLINEAR(raw_signal, 10)+
+    # Liquidity score using relative turnover ratio
+    adv60 = TS_MEAN(val, 60)
+    liq_score = SCALE(val / (adv60 + 1e-9))
+
+    # Combine momentum and liquidity, modulated by inverse Parkinson volatility
+    # This weights signals based on risk-adjusted trend persistence
+    raw_signal = (RANK(momentum_score) * liq_score) / (vol_smooth + 1e-9)
+
+    # Apply multi-stage smoothing to improve rank autocorrelation
+    # DECAYLINEAR effectively reduces churn while maintaining signal strength
+    final_factor = RANK(DECAYLINEAR(raw_signal, 20))
+
+    return final_factor
```

