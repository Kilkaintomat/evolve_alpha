# Фактор `6c175a47` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson volatility normalized trend persistence
    # Using a 60-day window to balance structural reliability against intra-day noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Momentum: Rank-normalized volume-weighted returns
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)

    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Extended window to 120 days to reduce sensitivity and improve signal persistence
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime_mask = np.tanh(3.0 * mkt_ret.rolling(120).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    raw_signal = (0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap)

    # 6. Recursive Smoothing: DECAYLINEAR for structural persistence and turnover control
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 180) + 0.5 * DECAYLINEAR(raw_signal, 360)) * regime_mask

    # 7. Non-linear Volatility Adjustment: SIGNEDPOWER suppresses high-risk/lottery names
    # Using power transform on relative volatility to penalize extreme tails more aggressively
    std_long = ret.rolling(252, min_periods=60).std() + 1e-9
    vol_penalty = SIGNEDPOWER(RANK(std_long), 2.0)
    final_signal = smoothed_signal / (1.0 + vol_penalty)

    # Return final rank
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8017 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8393 | она же до штрафа за оборот |
| `rank_ic` | +0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8553 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1470 | RankICIR на окне допуска |
| `sharpe_val` | -0.6535 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0511 | Calmar там же |
| `mdd_val` | +0.4012 | максимальная просадка там же |
| `b2_sharpe` | +0.4345 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0477 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0424 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.0455 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9633 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8363 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f4fdf29`; explore=`ca907563`; inspirations=`6ec6ba8e`, `62f7ecfb`

## Why this mutation
I am introducing a non-linear volatility penalty using SIGNEDPOWER to better discriminate against high-risk lottery stocks, while simultaneously refining the regime-mask to be less sensitive by using a wider 120-day lookback window. This addresses the high drawdown (mdd) and recency-weighted Martin ratio issues by forcing a more selective, regime-aware participation without falling into the trap of over-smoothing.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[fragile][high]
- strategy_mutation[beneficial][medium]

## Concrete changes from the parent
1. **Replaced linear volatility scaling with a non-linear regime-aware penalty using SIGNEDPOWER.** — Linear scaling often fails to aggressively penalize extreme volatility regimes. By using SIGNEDPOWER, we enforce a harsher impact on the extreme tail of high-volatility, low-quality stocks, effectively suppressing lottery-like behavior that degrades Martin_recency.
2. **Expanded the regime mask lookback window from 60 to 120 days and refined the threshold.** — The previous 60-day window was too sensitive to short-term market churn, causing erratic participation. A 120-day window provides a more stable context to gauge current market stress, preventing premature signal flip-flopping.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6c175a47` | 35 | evolved | +0.8017 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8f4fdf29` | 34 | evolved | +1.8327 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `545eb70b` | 33 | evolved | +2.1769 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a53b1fe3` | 25 | evolved | +2.2012 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8f4fdf29.py
+++ child/6c175a47.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs
+    # Unstacking core data for cross-sectional operations
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
@@ -12,37 +12,35 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    
-    # 1. Microstructure: Overnight gap signal
-    # Captured as log-return to maintain linearity; ZSCORE facilitates cross-sectional comparison
+
+    # 1. Microstructure: Normalized overnight gap signal
     overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # 60-day window balances stability and responsiveness
+    # 2. Path Quality: Parkinson volatility normalized trend persistence
+    # Using a 60-day window to balance structural reliability against intra-day noise
     parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outliers
+    # 3. Momentum: Rank-normalized volume-weighted returns
     vol_ma = vol.rolling(60).mean()
     mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
-    
+
     # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
+    # Extended window to 120 days to reduce sensitivity and improve signal persistence
+    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
+    regime_mask = np.tanh(3.0 * mkt_ret.rolling(120).mean() / mkt_vol)
 
-    # 5. Signal Synthesis: Decoupled combination
-    # Separation prevents the fast gap signal from being washed out by slower trends
-    raw_signal = 0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap
-    
-    # 6. Recursive Smoothing: DECAYLINEAR forces structural persistence
-    # 120/240 windows reduce noise and enforce sub-10x turnover targets
-    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
-    
-    # 7. Volatility adjustment: Dual-layer risk management
-    # Include 20-day realized vol to penalize spikes immediately, 252-day for long-term risk
-    fast_vol = TS_STD(ret, 20) + 1e-9
-    slow_vol = ret.rolling(252, min_periods=60).std() + 1e-9
-    final_signal = smoothed_signal / (fast_vol * 0.5 + slow_vol * 0.5)
-    
-    # Return cross-sectional rank for long-only book participation
+    # 5. Signal Synthesis: Weighted combination
+    raw_signal = (0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap)
+
+    # 6. Recursive Smoothing: DECAYLINEAR for structural persistence and turnover control
+    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 180) + 0.5 * DECAYLINEAR(raw_signal, 360)) * regime_mask
+
+    # 7. Non-linear Volatility Adjustment: SIGNEDPOWER suppresses high-risk/lottery names
+    # Using power transform on relative volatility to penalize extreme tails more aggressively
+    std_long = ret.rolling(252, min_periods=60).std() + 1e-9
+    vol_penalty = SIGNEDPOWER(RANK(std_long), 2.0)
+    final_signal = smoothed_signal / (1.0 + vol_penalty)
+
+    # Return final rank
     return RANK(final_signal)
```

