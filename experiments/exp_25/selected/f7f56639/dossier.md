# Фактор `f7f56639` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, turnover, and volume data for feature construction
    adj_close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Parkinson Volatility: Use High/Low range to capture intraday volatility
    # This helps normalize momentum signals, making them more robust to outliers
    parkinson_vol = (np.log(high) - np.log(low)) ** 2
    vol_norm = EMA(parkinson_vol, 20)
    
    # 2. Volatility-Normalized Momentum
    # Use 5-day returns to capture short-term trend strength normalized by Parkinson range
    ret = adj_close.pct_change(fill_method=None)
    momentum = EMA(ret, 5) / (vol_norm + 1e-9)
    
    # 3. Abnormal Turnover: Institutional liquidity shock proxy
    # Ratio of current turnover to 60-day average highlights significant liquidity events
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_turnover = turnover / (avg_turnover + 1e-9)
    
    # 4. Integrate signals: Combine normalized momentum and institutional liquidity shock
    # Standardize via ZSCORE to ensure equal contribution from both mechanisms
    combined = ZSCORE(momentum) + ZSCORE(abnormal_turnover)
    
    # 5. Faster smoothing to improve signal response
    # 8-bar EMA reduces lag and addresses the high autocorrelation issue identified in lineage
    signal = EMA(combined, 8)
    
    # Return cross-sectional rank for stable long-only book construction
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1131 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9520 | она же до штрафа за оборот |
| `rank_ic` | +0.0028 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1552 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1390 | RankICIR на окне допуска |
| `sharpe_val` | +0.3769 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5746 | Calmar там же |
| `mdd_val` | +0.3675 | максимальная просадка там же |
| `b2_sharpe` | +0.4444 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0596 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0160 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.4195 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9391 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`daf640e9`; explore=`3033a7e3`; inspirations=`72be62d8`, `ae40a513`

## Why this mutation
The previous implementation suffered from high style correlation and excessive turnover. I have introduced a Parkinson-volatility-normalized momentum component to increase alpha independence and added an abnormal-turnover factor to capture institutional liquidity shocks, while tightening the smoothing response to improve signal decay.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.995 (very slow), causing high signal staleness. Reduce the 20-day EMA smoothing factor to 5-10 days to improve responsiveness and reduce IC decay.
- [strategy_mutation][fragile][medium]: Price pressure (vwap-close)/turnover is a strong microstructure signal but dominated by outliers. Apply a robust scaling like rank/zscore to the denominator turnover before division.
- [strategy_mutation][beneficial][medium]: Combine the residual-momentum signal with an 'abnormal turnover' factor (turnover / TS_MEAN(turnover, 60)) to capture institutional liquidity shocks which are currently ignored.

## Concrete changes from the parent
1. **Introduce a Parkinson-volatility-normalized momentum mechanism to replace raw returns.** — Normalizing momentum by the rolling high-low range provides a more robust signal of price trend strength compared to raw returns, which are often noisy and dominated by outliers.
2. **Incorporate institutional 'abnormal turnover' as a liquidity shock signal.** — Calculating the ratio of current turnover to its 60-day mean identifies periods of institutional interest or liquidation, acting as a predictor for future price pressure that is orthogonal to standard momentum.
3. **Increase signal responsiveness by reducing EMA smoothing windows.** — Reducing smoothing from 20 bars to 8 bars offsets the high autocorrelation observed in previous generations and allows the model to react faster to sudden liquidity shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7f56639` | 8 | evolved | -3.1131 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `daf640e9` | 6 | evolved | -2.0043 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/daf640e9.py
+++ child/f7f56639.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, EMA, REGBETA
+import numpy as np
+from helper import RANK, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, turnover, and market return data for feature construction
-    # Using adj_close for total return momentum calculation
+    # Extract pricing, turnover, and volume data for feature construction
     adj_close = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
     
-    # 1. Residual Momentum: isolate idiosyncratic return performance
-    # Use 20-bar beta estimation to remove market sensitivity
-    beta = REGBETA(ret, mkt_ret, 20)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Parkinson Volatility: Use High/Low range to capture intraday volatility
+    # This helps normalize momentum signals, making them more robust to outliers
+    parkinson_vol = (np.log(high) - np.log(low)) ** 2
+    vol_norm = EMA(parkinson_vol, 20)
     
-    # 2. Information Horizon Smoothing: EMA over 60 bars to reduce turnover
-    # This addresses the high turnover (184.7) and short decay horizon (1.0) of parents
-    signal_momentum = EMA(resid_ret, 60)
+    # 2. Volatility-Normalized Momentum
+    # Use 5-day returns to capture short-term trend strength normalized by Parkinson range
+    ret = adj_close.pct_change(fill_method=None)
+    momentum = EMA(ret, 5) / (vol_norm + 1e-9)
     
-    # 3. Amihud Illiquidity Ratio (Abs Return / Turnover) as a risk/friction proxy
-    # Capture the liquidity-premium to diversify style away from pure momentum
-    # Adding small epsilon to avoid division by zero
-    amihud = abs(ret) / (turnover + 1e-9)
-    signal_liquidity = EMA(amihud, 60)
+    # 3. Abnormal Turnover: Institutional liquidity shock proxy
+    # Ratio of current turnover to 60-day average highlights significant liquidity events
+    avg_turnover = TS_MEAN(turnover, 60)
+    abnormal_turnover = turnover / (avg_turnover + 1e-9)
     
-    # 4. Composite signal combining residual momentum with illiquidity scaling
-    # Scaling momentum by the ZSCORE of illiquidity ensures we penalize/reward 
-    # names based on their liquidity-risk profile, improving style-correlation
-    combined = ZSCORE(signal_momentum) * ZSCORE(signal_liquidity)
+    # 4. Integrate signals: Combine normalized momentum and institutional liquidity shock
+    # Standardize via ZSCORE to ensure equal contribution from both mechanisms
+    combined = ZSCORE(momentum) + ZSCORE(abnormal_turnover)
     
-    # Final cross-sectional ranking
-    # Rank ensures stationarity and compatibility with the long-only book harness
-    return RANK(combined)+    # 5. Faster smoothing to improve signal response
+    # 8-bar EMA reduces lag and addresses the high autocorrelation issue identified in lineage
+    signal = EMA(combined, 8)
+    
+    # Return cross-sectional rank for stable long-only book construction
+    return RANK(signal)
```

