# Фактор `82651b54` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    # Using adj_close for returns and turnover/volume for microstructure
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM)
    # Captures current market correlations more effectively than fixed windows
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Refined Amihud liquidity-adjusted momentum penalty
    # Interacting with turnover helps filter out retail noise vs institutional liquidity
    amihud_score = res_ret / (v + 1e-9) * (1.0 + turnover)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths, tightening clip to 2.0 to reduce signal noise
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))

    # 4. Falling Knife Penalty (Distance to 252-day high)
    # Avoids assets in prolonged corrections to improve Martin Recency
    rolling_max = TS_MAX(c, 252)
    dist_to_max = (c - rolling_max) / (rolling_max + 1e-9)
    momentum_filter = (1.0 + 0.5 * RANK(dist_to_max))

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and stability
    combined_signal = amihud_score * vol_dampener * momentum_filter

    # 6. Adaptive Smoothing
    # Increased to 126-bar EMA to reduce turnover and transaction costs
    smoothed_trend = EMA(combined_signal, 126)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8833 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9616 | она же до штрафа за оборот |
| `rank_ic` | +0.0236 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9919 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0102 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3031 | RankICIR на окне допуска |
| `sharpe_val` | +1.5303 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8430 | Calmar там же |
| `mdd_val` | +0.2626 | максимальная просадка там же |
| `b2_sharpe` | +2.7536 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4501 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1004 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.3258 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9767 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`b08b95a3`; explore=`0195e4f0`; inspirations=`d662eb15`, `f7fa82e9`

## Why this mutation
I am addressing the high turnover and autocorrelation issues identified in the parent programs by increasing smoothing and tightening volatility constraints. I introduce a distance-to-high penalty to address drawdown sensitivity and refine the liquidity adjustment using a turnover interaction, keeping the mechanism grounded in proven microstructure principles.

## Insights used
- [strategy_mutation][harmful][high]: The current signal turnover (46.8) is high relative to the autocorr (0.908), hurting fitness via the 0.0025 multiplier. Increase the EMA smoothing window from 63 to 126 to reduce churn.
- [mechanism_expansion][beneficial][high]: The amihud_score (res_ret/volume) is a strong liquidity bias. Introduce an interaction with 'turnover' (volume/shares_out) to better differentiate between retail-driven volatility and institutional liquidity constraints.
- [strategy_mutation][beneficial][high]: The negative martin_recency indicates the strategy suffers from drawdowns. Incorporate a 'distance to rolling 252-day high' penalty term to avoid catching falling knives during prolonged corrections.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 63 to 126 bars to reduce signal churn and transaction costs.** — High signal turnover penalized the fitness metric directly; extending the smoothing window lowers the frequency of trades for the long-only book, preserving capital.
2. **Incorporated a 'distance to rolling 252-day high' penalty term to detect and avoid 'falling knives'.** — This structural penalty suppresses names in deep drawdowns, which are prone to further underperformance and tail risk, directly addressing the negative Martin recency.
3. **Refined the liquidity-adjusted return by interacting the Amihud score with daily turnover ratio.** — By multiplying the price impact metric by turnover, the factor better discriminates between institutional liquidity and retail-driven volatility, prioritizing names where price moves are more likely to be sustainable.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `82651b54` | 23 | evolved | +3.8833 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b08b95a3` | 20 | evolved | +2.4185 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91914eac` | 15 | evolved | +3.8000 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b08b95a3.py
+++ child/82651b54.py
@@ -1,47 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T
+from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Core data unstacking for cross-sectional processing
+    # Using adj_close for returns and turnover/volume for microstructure
     c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Responsive Beta-neutralization (30-day EWM)
+    # Captures current market correlations more effectively than fixed windows
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 2. Refined Amihud liquidity-adjusted momentum penalty
+    # Interacting with turnover helps filter out retail noise vs institutional liquidity
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + turnover)
 
-    # 3. Path Quality: Volatility-normalized trend persistence (Parkinson dampening)
-    parkinson = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Suppress unstable price paths, tightening clip to 2.0 to reduce signal noise
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))
 
-    # 4. Overnight Alpha: Captures information diffusion in open gaps
-    gap = np.log(o / (prev_c + 1e-9))
+    # 4. Falling Knife Penalty (Distance to 252-day high)
+    # Avoids assets in prolonged corrections to improve Martin Recency
+    rolling_max = TS_MAX(c, 252)
+    dist_to_max = (c - rolling_max) / (rolling_max + 1e-9)
+    momentum_filter = (1.0 + 0.5 * RANK(dist_to_max))
 
-    # 5. Macro Regime Filter: Softened tanh filter for consistent participation
-    # Gain reduced to 4.0 to prevent signal zeroing in intermediate volatility
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(4.0 * (mkt_ema_fast - mkt_ema_slow))
+    # 5. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and stability
+    combined_signal = amihud_score * vol_dampener * momentum_filter
 
-    # 6. Raw Alpha Construction
-    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.2 * RANK(trend_consistency) + 0.2 * RANK(gap)
-    raw_signal = raw_signal * regime_mask
+    # 6. Adaptive Smoothing
+    # Increased to 126-bar EMA to reduce turnover and transaction costs
+    smoothed_trend = EMA(combined_signal, 126)
 
-    # 7. Multi-horizon Signal Blending: Combine 60d and 180d decay to balance responsiveness and cost
-    # This hybrid approach captures both short-term microstructure alpha and long-term trend persistence
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 180)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-
-    # Return final cross-sectional rank for long-only book participation
-    return RANK(smoothed_signal)+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

