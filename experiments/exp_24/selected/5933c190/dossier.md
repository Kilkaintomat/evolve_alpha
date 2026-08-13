# Фактор `5933c190` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Execution Pressure (Close vs VWAP)
    # Captures immediate feedback from intraday order flow pressure.
    pressure = (c - vw) / (c + 1e-9)
    
    # 2. Relative Liquidity: Log-transformed volume ratio 
    # Log transform dampens extreme liquidity spikes that cause noise-driven signal turnover.
    vol_rel = np.log1p(v / v.rolling(60).median())
    
    # 3. Raw Alpha: Cross-sectional interaction of pressure and liquidity
    # Signal strength is conditioned by active volume participation.
    raw_signal = pressure * vol_rel
    
    # 4. Market Neutralization: Remove systemic market beta
    # Residualizing returns relative to market is done via REGBETA on the input returns.
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    
    # Combine the microstructure alpha with the residual return signal
    # This captures both execution noise and fundamental idiosyncratic momentum.
    combined_signal = raw_signal + RANK(res_ret)
    
    # 5. Smoothing: Faster DECAYLINEAR (8-bar) reduces churn while keeping signal relevance.
    # Shortening the window improves reaction speed to microstructure anomalies.
    smoothed_signal = DECAYLINEAR(combined_signal, 8)
    
    # Return final ranking: cross-sectional ordering captures alpha.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6682 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9223 | она же до штрафа за оборот |
| `rank_ic` | +0.0081 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6380 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2433 | RankICIR на окне допуска |
| `sharpe_val` | +0.7629 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9346 | Calmar там же |
| `mdd_val` | +0.3281 | максимальная просадка там же |
| `b2_sharpe` | +1.5859 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2647 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0621 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.6243 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9382 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9906 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a440d1a6`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a5539680`

## Why this mutation
The parent strategy suffered from high turnover and sensitivity to liquidity noise. By replacing the flat spread proxy with a robust VWAP-to-Close execution pressure metric and adding a non-linear volume normalization, we improve signal quality while reducing churn through a more responsive decay mechanism.

## Insights used
- The current signal uses (h/l) * (v/avg_v). Explore adding a non-linear transform like LOG to the volume ratio to dampen the impact of extreme liquidity spikes on the signal ranking.
- Introduce a new mechanism: use VWAP to Close price ratio. This captures potential slippage and execution pressure, which is more robust than simple High/Low ratios.
- The signal decay (15-day DECAYLINEAR) is too slow for microstructure anomalies, causing high churn (turnover_reg=0.109). Reduce the smoothing window or switch to a faster decay to improve signal responsiveness.

## Concrete changes from the parent
1. **Replaced high-low spread proxy with a VWAP-to-close execution pressure metric.** — Execution pressure from VWAP divergence is a more reliable indicator of short-term order flow imbalances than simple high-low spreads, which are often prone to liquidity noise.
2. **Implemented a log-transformed relative volume normalization.** — Using log(volume / 60-day median volume) dampens the impact of extreme outliers in volume spikes, which previously caused volatile signal swings.
3. **Reduced DECAYLINEAR window from 15 to 8 bars.** — A shorter decay window allows the signal to react faster to microstructure anomalies, improving the capture of short-term price discovery while better aligning with the intended signal horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5933c190` | 8 | evolved | +1.6682 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a440d1a6` | 7 | evolved | +2.5146 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a440d1a6.py
+++ child/5933c190.py
@@ -1,49 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR
+from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
+    # Unstacking core data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    pc = panel['close'].shift(1).unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
 
-    # Component 1: Execution pressure (return-based deviation from vwap)
-    exec_pressure = (c - vwap) / (c + 1e-9)
-
-    # Component 2: Overnight gap vs Intraday return
-    # Captures mean reversion or momentum in the overnight period
-    gap = (o / pc) - 1.0
-    intraday = (c / o) - 1.0
-    gap_signal = gap - intraday
-
-    # Component 3: Beta-neutral residual return
-    # Use 60-day window for faster beta adaptation
-    beta = REGBETA(ret, mkt_ret, 60)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
-
-    # Component 4: Liquidity-weighted impact
-    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
-
-    # Combine signals and standardize
-    # Incorporate gap signal to diversify information source
-    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)
-
-    # Use responsive 30-day Parkinson range volatility for regime scaling
-    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()
-
-    # Apply agility-focused smoothing
-    # 20-day decay window balances stability with responsiveness
-    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
-    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)
-
-    # Return final rank for long-only book eligibility
+    # 1. Microstructure: Execution Pressure (Close vs VWAP)
+    # Captures immediate feedback from intraday order flow pressure.
+    pressure = (c - vw) / (c + 1e-9)
+    
+    # 2. Relative Liquidity: Log-transformed volume ratio 
+    # Log transform dampens extreme liquidity spikes that cause noise-driven signal turnover.
+    vol_rel = np.log1p(v / v.rolling(60).median())
+    
+    # 3. Raw Alpha: Cross-sectional interaction of pressure and liquidity
+    # Signal strength is conditioned by active volume participation.
+    raw_signal = pressure * vol_rel
+    
+    # 4. Market Neutralization: Remove systemic market beta
+    # Residualizing returns relative to market is done via REGBETA on the input returns.
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+    
+    # Combine the microstructure alpha with the residual return signal
+    # This captures both execution noise and fundamental idiosyncratic momentum.
+    combined_signal = raw_signal + RANK(res_ret)
+    
+    # 5. Smoothing: Faster DECAYLINEAR (8-bar) reduces churn while keeping signal relevance.
+    # Shortening the window improves reaction speed to microstructure anomalies.
+    smoothed_signal = DECAYLINEAR(combined_signal, 8)
+    
+    # Return final ranking: cross-sectional ordering captures alpha.
     return RANK(smoothed_signal)
```

