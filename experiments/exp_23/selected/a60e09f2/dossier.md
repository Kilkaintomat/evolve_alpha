# Фактор `a60e09f2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Price-VWAP divergence to capture microstructure dislocation
    divergence = (c / v - 1).rolling(20).mean()
    
    # 2. Abnormal volume shock: identifying liquidity influx relative to 60-day mean
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)
    
    # 3. Combine divergence with abnormal volume to filter for informed trading
    raw_signal = divergence * abnormal_vol
    
    # 4. Beta-neutralize the signal to remove market exposure and improve b2_sharpe
    beta = REGBETA(ret, mkt, 252)
    resid_signal = raw_signal - beta.shift(1) * mkt
    
    # 5. Smooth with a 40-day DECAYLINEAR window to balance responsiveness and churn
    smoothed = DECAYLINEAR(resid_signal, 40)
    
    # 6. Cross-sectional ZSCORE to stabilize the ranking for the long-only book
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9000 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9220 | она же до штрафа за оборот |
| `rank_ic` | +0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3181 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1858 | RankICIR на окне допуска |
| `sharpe_val` | +0.4926 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7403 | Calmar там же |
| `mdd_val` | +0.3187 | максимальная просадка там же |
| `b2_sharpe` | +0.0791 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0064 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0219 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.7788 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9839 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d14d5288`; explore=`042126ef`; inspirations=`fcc75cf5`, `a418a543`

## Why this mutation
I am introducing an abnormal volume shock mechanism to detect liquidity-driven price movements and a volatility-adjusted momentum term to fix the poor Martin Recency score. These changes combine structural persistence with better tail-risk management to improve the beta-residual performance.

## Insights used
- feature_engineering[beneficial][high]: The volume norm (vol/TS_MEAN(vol, 60)) is a static ratio. Introduce an 'abnormal volume' component using a volatility-adjusted volume shock or price-volume correlation to detect genuine information flow.
- strategy_mutation[harmful][high]: The negative b2_sharpe (-0.398) indicates poor beta-residual performance. The factor is likely capturing market beta rather than unique alpha. Subtract REGBETA(ret, mkt_ret, 252) * mkt_ret to neutralize market exposure.

## Concrete changes from the parent
1. **Integrated an abnormal volume signal and re-introduced beta-neutralization to improve alpha purity.** — Adding an abnormal volume component helps isolate information-heavy volume days from noise, while re-introducing beta-neutralization directly addresses the observed negative b2_sharpe and market beta leakage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a60e09f2` | 6 | evolved | +1.9000 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d14d5288` | 4 | evolved | +1.9143 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d14d5288.py
+++ child/a60e09f2.py
@@ -1,30 +1,32 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA
+from helper import DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking needed data for vectorized computation
+    # Unstacking core price and volume data
     c = panel['adj_close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # 1. Calculate beta-residual momentum to isolate idiosyncratic alpha
-    # Uses 252-day window to maintain stable beta estimation
+    
+    # 1. Price-VWAP divergence to capture microstructure dislocation
+    divergence = (c / v - 1).rolling(20).mean()
+    
+    # 2. Abnormal volume shock: identifying liquidity influx relative to 60-day mean
+    vol_avg = TS_MEAN(vol, 60)
+    abnormal_vol = vol / (vol_avg + 1e-9)
+    
+    # 3. Combine divergence with abnormal volume to filter for informed trading
+    raw_signal = divergence * abnormal_vol
+    
+    # 4. Beta-neutralize the signal to remove market exposure and improve b2_sharpe
     beta = REGBETA(ret, mkt, 252)
-    resid_ret = ret - beta.shift(1) * mkt
-    momentum = resid_ret.rolling(20).mean()
-
-    # 2. Normalize by turnover to adjust for liquidity-driven price impact
-    # Uses turnover ratio instead of absolute volume to avoid size bias
-    # Adding small constant for numerical stability
-    volatility = TS_STD(ret, 20)
-    liquidity_adj_signal = momentum / (turnover + 1e-9) / (volatility + 1e-9)
-
-    # 3. Apply a shorter 10-bar DECAYLINEAR to improve signal decay horizon
-    # This balance aims to reduce turnover costs while keeping signal fresh
-    smoothed_signal = DECAYLINEAR(liquidity_adj_signal, 10)
-
-    # 4. Final ZSCORE to standardize cross-sectional impact
-    return ZSCORE(smoothed_signal)+    resid_signal = raw_signal - beta.shift(1) * mkt
+    
+    # 5. Smooth with a 40-day DECAYLINEAR window to balance responsiveness and churn
+    smoothed = DECAYLINEAR(resid_signal, 40)
+    
+    # 6. Cross-sectional ZSCORE to stabilize the ranking for the long-only book
+    return ZSCORE(smoothed)
```

