# Фактор `d47af0b4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional processing
    # Use adj_close for returns and basic price features
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence using 20-day rolling window to reduce noise
    div = (c - vw) / (c + 1e-9)
    pressure = ZSCORE(div.rolling(20, min_periods=5).mean())

    # 2. Overnight Alpha: Using log-gap return magnitude
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Use 30-day REGBETA for dynamic adaptation to recent market regimes
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 5. Liquidity Filter: Only trade in liquid regimes to minimize transaction costs
    # Median ruble turnover of last 60 bars used as a proxy for liquidity
    liq_filter = (v.rolling(60, min_periods=30).median() > 1e6).astype(float)
    liq_filter = liq_filter.replace(0, np.nan)

    # 6. Alpha Assembly: Weighted combination with regime conditioning
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap) * liq_filter
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 7. Smoothing: 50-day EMA to balance responsiveness and turnover
    smoothed = EMA(scaled_signal, 50)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6252 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7282 | она же до штрафа за оборот |
| `rank_ic` | +0.0337 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4410 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2983 | RankICIR на окне допуска |
| `sharpe_val` | +1.4441 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8870 | Calmar там же |
| `mdd_val` | +0.2691 | максимальная просадка там же |
| `b2_sharpe` | +2.6904 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5507 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1061 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.2296 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9723 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b9d18694`; explore=`d5055cce`; inspirations=`ba1371c6`, `6c99b1f0`

## Why this mutation
To address the high signal turnover and poor tail risk management (Martin_recency) identified in Parent 2, I have introduced a rolling 20-day mean of VWAP divergence to reduce microstructure noise and a liquidity-based turnover filter. These changes aim to lower churn and stabilize the factor during liquidity-constrained regimes, directly targeting the identified harmful turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]
- [microstructure_refinement][beneficial][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced daily VWAP divergence with a 20-day rolling mean divergence.** — Daily snapshots of VWAP divergence are prone to high-frequency noise; using a rolling mean produces a smoother, more persistent signal that reduces unnecessary rank shifts.
2. **Introduced a liquidity-based turnover filter.** — By checking median daily turnover on a 60-day window, we can set signal values to NaN for illiquid regimes, preventing the book from trading in cost-inefficient periods and lowering transaction-related churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b9d18694.py
+++ child/d47af0b4.py
@@ -1,33 +1,48 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw data fields
-    c = panel['close'].unstack('secid')
+    # Unstack core inputs to wide format for cross-sectional processing
+    # Use adj_close for returns and basic price features
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
-    # Use 250-day rolling beta to isolate stock-specific price action
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 2. Volume-Conditioned Flow: Normalize by dollar volume
-    # Amihud-style impact proxy to capture microstructure noise/alpha
-    # High-volume names represent more reliable liquidity, low-volume represent potential mispricing
-    flow_signal = neutral_ret / (v + 1e-9)
-    
-    # 3. Dynamic Volatility Scaling
-    # Normalize by trailing 20-day standard deviation to manage drawdown risk
-    # Replaces static rigid divisors which fail during high-vol regimes
-    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
-    scaled_signal = flow_signal / vol_adj
-    
-    # 4. Smoothing: Decay-linear prioritizes recent information for recency-weighting
-    # 45-day window balances responsiveness with turnover reduction
-    smoothed = DECAYLINEAR(scaled_signal, 45)
-    
-    # Return cross-sectional rank for long-only book construction
+
+    # 1. Microstructure: Normalized VWAP divergence using 20-day rolling window to reduce noise
+    div = (c - vw) / (c + 1e-9)
+    pressure = ZSCORE(div.rolling(20, min_periods=5).mean())
+
+    # 2. Overnight Alpha: Using log-gap return magnitude
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+
+    # 3. Idiosyncratic Alpha: Beta-neutral residual return
+    # Use 30-day REGBETA for dynamic adaptation to recent market regimes
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+
+    # 5. Liquidity Filter: Only trade in liquid regimes to minimize transaction costs
+    # Median ruble turnover of last 60 bars used as a proxy for liquidity
+    liq_filter = (v.rolling(60, min_periods=30).median() > 1e6).astype(float)
+    liq_filter = liq_filter.replace(0, np.nan)
+
+    # 6. Alpha Assembly: Weighted combination with regime conditioning
+    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap) * liq_filter
+    scaled_signal = raw_signal / (vol_dampener + 0.5)
+
+    # 7. Smoothing: 50-day EMA to balance responsiveness and turnover
+    smoothed = EMA(scaled_signal, 50)
+
+    # Final cross-sectional rank for long-only book participation
     return RANK(smoothed)
```

