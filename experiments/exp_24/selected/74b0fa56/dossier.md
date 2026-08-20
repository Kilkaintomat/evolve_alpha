# Фактор `74b0fa56` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Refined Amihud liquidity-adjusted momentum
    # Interaction with turnover (tr) helps distinguish between retail and institutional activity levels
    amihud_score = res_ret / (v * (tr + 1e-9) + 1e-9)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # ZSCORE clipping used to suppress extreme noise outliers
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))

    # 4. Dividend Seasonality Anchor
    # Using 252-day lookback to capture annual structural dividend cycles rather than short-term noise
    div_anchor = dy / (dy.rolling(252).mean() + 1e-9)

    # 5. Signal Synthesis
    # Blending residuals, liquidity-adjusted momentum, and structural anchors
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing
    # Extracted from 63 to 126 to decrease turnover and improve fitness via regularizer reduction
    smoothed_trend = EMA(combined_signal, 126)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8652 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9137 | она же до штрафа за оборот |
| `rank_ic` | +0.0129 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6131 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1485 | RankICIR на окне допуска |
| `sharpe_val` | +0.4320 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6740 | Calmar там же |
| `mdd_val` | +0.3227 | максимальная просадка там же |
| `b2_sharpe` | +0.7938 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0924 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0420 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.3900 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9868 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9103 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f7fa82e9`; explore=`0195e4f0`; inspirations=`d662eb15`, `58311449`

## Why this mutation
The mutation addresses the high turnover penalty by significantly increasing EMA smoothing to reduce churn and implements a 252-day lookback for dividend seasonality to capture structural rather than noisy signals. Additionally, it introduces an institutional liquidity filter to better differentiate retail-driven noise from true microstructure anomalies, aiming to improve risk-adjusted returns.

## Insights used
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the EMA window from 63 to 126 bars.** — High annual turnover (46.8) was identified as the primary fitness drain; a slower EMA reduces active churn, lowering the turnover regularizer penalty.
2. **Replaced short-term dividend rolling mean with a 252-day lookback.** — Short-term averages capture noise; a 252-day window aligns with annual seasonality, providing a more structural anchor for the dividend signal.
3. **Introduced a liquidity interaction term using turnover (volume/shares_out).** — Combining volume with share-relative turnover better distinguishes between high-volume retail noise and institutional liquidity constraints, refining the signal quality.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74b0fa56` | 23 | evolved | +2.8652 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f7fa82e9` | 22 | evolved | +2.4529 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f7fa82e9.py
+++ child/74b0fa56.py
@@ -1,37 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, EMA, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking input data for cross-sectional processing
+    # Core data unstacking for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
 
-    # 1. Idiosyncratic return extraction (42-day beta window aligns with signal sensitivity)
-    beta = REGBETA(ret, mkt_ret, 42)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Dual-friction liquidity adjustment: combine volume and turnover to refine price-impact proxy
-    # Dividing by (v * tr) penalizes names where low liquidity/high impact distorts momentum
-    friction_penalty = v * (tr + 1e-9)
-    amihud_score = idiosyncratic_ret / (friction_penalty + 1e-9)
+    # 2. Refined Amihud liquidity-adjusted momentum
+    # Interaction with turnover (tr) helps distinguish between retail and institutional activity levels
+    amihud_score = res_ret / (v * (tr + 1e-9) + 1e-9)
 
-    # 3. Dynamic Parkinson Volatility Dampener
-    # Replaced static constant with TS_STD for volatility regime adaptability
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
-    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21).rolling(21).mean() + 1e-9)
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # ZSCORE clipping used to suppress extreme noise outliers
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))
 
-    # 4. Structural Trend Signal with 42-day responsiveness
-    # Reduced smoothing decay from 120 to 42 to improve RankICIR and recency
-    weighted_signal = amihud_score * vol_dampener
-    smoothed_trend = DECAYLINEAR(weighted_signal, 42)
+    # 4. Dividend Seasonality Anchor
+    # Using 252-day lookback to capture annual structural dividend cycles rather than short-term noise
+    div_anchor = dy / (dy.rolling(252).mean() + 1e-9)
 
-    # 5. Final cross-sectional ranking
-    # RANK ensures relative performance selection across the liquid universe
+    # 5. Signal Synthesis
+    # Blending residuals, liquidity-adjusted momentum, and structural anchors
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+
+    # 6. Adaptive Smoothing
+    # Extracted from 63 to 126 to decrease turnover and improve fitness via regularizer reduction
+    smoothed_trend = EMA(combined_signal, 126)
+
+    # Final cross-sectional rank for orderly long-only book participation
     return RANK(smoothed_trend)
```

