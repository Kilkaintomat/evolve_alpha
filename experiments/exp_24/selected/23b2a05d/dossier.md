# Фактор `23b2a05d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures and ensure liquidity focus
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Overnight Gap: capture microstructure inefficiency
    overnight_gap = np.log(o / (c_prev + 1e-9))

    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    spread_proxy = (np.log(h / l + 1e-9))**2
    # Using rolling mean to rank liquidity relative to the universe
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 4. Relative Volume: Identify structural volume growth over recent 60-day window
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 5. Hybrid Signal: Combined momentum, gap, volume, and liquidity quality
    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * rel_vol * liquidity_quality

    # 6. Smoothing: Increase EMA window to 180 to reduce turnover regularizer penalty
    ema_smooth = EMA(raw_signal, 180)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 60-day window 
    # A faster window allows for better adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6140 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0969 | она же до штрафа за оборот |
| `rank_ic` | +0.0146 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0098 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2152 | RankICIR на окне допуска |
| `sharpe_val` | +0.6096 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9366 | Calmar там же |
| `mdd_val` | +0.2741 | максимальная просадка там же |
| `b2_sharpe` | +0.1898 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0227 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0369 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +193.1694 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8064 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`78b292fa`; explore=`699b8d04`; inspirations=`cad0125d`, `0665c989`

## Why this mutation
I am combining precision optimization (increasing smoothing windows to reduce turnover regularizer impact) with targeted innovation (introducing a robust overnight gap component to capture microstructure inefficiencies). This hybrid strategy addresses the high turnover and liquidity-drag issues observed in the lineage while maintaining the core idiosyncratic alpha mechanism.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (120.6) significantly penalizes fitness. Strategy currently uses 60-day EMA and volatility-based signaling which churns too much. Mutation: Increase EMA window to 120-180 days to reduce turnover.
- [strategy_mutation][beneficial][high]: The signal combines momentum and volume without accounting for overnight/intraday splits. Mutation: Introduce an overnight gap component (open/close) to capture microstructure inefficiencies that outperform daily momentum.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by raising the EMA window from 60 to 180 days to lower signal churn.** — High turnover generates a significant regularizer penalty on fitness; extending the smoothing window forces the signal to capture persistent rather than transient regime components.
2. **Integrated an overnight gap return component into the signal synthesis.** — Microstructure inefficiencies often manifest in the open/close gap, providing a distinct return source that complements momentum and helps de-correlate from raw price drift.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `23b2a05d` | 37 | evolved | +1.6140 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `78b292fa` | 36 | evolved | +2.0176 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/78b292fa.py
+++ child/23b2a05d.py
@@ -1,46 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack core data structures and ensure liquidity focus
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
+
+    # 2. Overnight Gap: capture microstructure inefficiency
+    overnight_gap = np.log(o / (c_prev + 1e-9))
+
+    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
+    spread_proxy = (np.log(h / l + 1e-9))**2
+    # Using rolling mean to rank liquidity relative to the universe
+    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))
+
+    # 4. Relative Volume: Identify structural volume growth over recent 60-day window
+    vol_mean = v.rolling(60).mean() + 1e-9
+    rel_vol = v / vol_mean
+
+    # 5. Hybrid Signal: Combined momentum, gap, volume, and liquidity quality
+    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * rel_vol * liquidity_quality
+
+    # 6. Smoothing: Increase EMA window to 180 to reduce turnover regularizer penalty
+    ema_smooth = EMA(raw_signal, 180)
     
-    # 1. Idiosyncratic component: residualize returns to focus on stock-specific skill
-    beta = REGBETA(ret, mkt_ret, 60)
-    idio_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 2. Microstructure: Normalized overnight gap signal
-    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 60-day window 
+    # A faster window allows for better adaptation to regime shifts
+    beta = REGBETA(ret, mkt, 60)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
 
-    # 3. Path Quality: Adaptive Parkinson-vol-normalized trend consistency
-    # Use 40-day window to align with observed information decay
-    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
-    parkinson = log_range.rolling(40, min_periods=20).mean()
-    trend_consistency = RANK(RSQUARE_T(c, 40) / (parkinson + 1e-9))
-
-    # 4. Regime Filter: Market volatility normalization
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    regime_mask = np.tanh(1.5 * mkt_ret.rolling(60).mean() / mkt_vol)
-
-    # 5. Signal Synthesis: Combine gap, trend, and idio_ret
-    # Added idiosyncratic return to capture stock-specific alpha
-    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(idio_ret) + 0.3 * overnight_gap)
-    
-    # 6. Recursive Smoothing: Long decay to reduce turnover
-    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 240)) * regime_mask
-    
-    # 7. Vol-of-Vol Dampener: Reject unstable regimes (high vol-of-vol)
-    # Parkinson vol volatility captures structural shifts in the name
-    vol_of_vol = parkinson.rolling(20).std() + 1e-9
-    dampener = 1.0 / (1.0 + RANK(vol_of_vol))
-    
-    # Return final signal scaled by volatility stability
-    return RANK(smoothed_signal * dampener)+    # Final cross-sectional ranking for orderly long-only book participation
+    return RANK(residual_alpha)
```

