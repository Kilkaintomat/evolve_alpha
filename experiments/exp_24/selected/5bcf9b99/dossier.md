# Фактор `5bcf9b99` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic Risk Component: Beta-neutral returns using 252-day estimation window
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path Quality: Trend persistence normalized by Parkinson volatility to ensure return quality
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends while reducing noise from price-only momentum
    mom_weighted = (c / c.shift(60) - 1) * ZSCORE(vol.rolling(60).mean())
    
    # 4. Regime Mask: Simple local market-volatility filtering instead of macro-conditional noise
    mkt_ema = EMA(mkt_ret, 60)
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ema / mkt_vol)

    # 5. Signal Synthesis: Additive construction focusing on strongest persistent components
    # Relegating reversal proxies to secondary importance; prioritizing trend consistency and momentum
    raw_signal = (0.5 * ZSCORE(trend_consistency) + 0.3 * ZSCORE(mom_weighted) + 0.2 * ZSCORE(idiosyncratic_ret))
    
    # 6. Optimized Smoothing: Using longer DECAYLINEAR windows to curb annual signal turnover and fit information horizon
    # Longer windows stabilize rankings and reduce the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask
    
    # Rank final cross-sectional output
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2121 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2987 | она же до штрафа за оборот |
| `rank_ic` | +0.0122 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3333 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1797 | RankICIR на окне допуска |
| `sharpe_val` | -0.2171 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1504 | Calmar там же |
| `mdd_val` | +0.4287 | максимальная просадка там же |
| `b2_sharpe` | +0.3035 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0436 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0271 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.6572 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9437 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8824 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69e21568`; explore=`8a7f9905`; inspirations=`8ee0e312`, `9bc9d05a`

## Why this mutation
This mutation focuses on stabilizing the highly volatile turnover profile by replacing the complex, noise-heavy macro-conditioned mask with a robust, volume-weighted trend persistence mechanism. By incorporating a volatility-normalized signal construction and extending signal horizons, we aim to reduce churn while preserving the alpha generation capability.

## Insights used
- Factor signal turnover (122.9) is extremely high, penalizing fitness via regularizer (0.307). Current smoothing (EMA 200/60) is insufficient. Increase EMA windows or apply stronger decay to stabilize rankings.
- The 'regime_mask' uses complex macro-conditional logic which potentially introduces noise or misaligns with signal. Simplify the mask using only local price-volume trends to reduce style correlation and improve rank consistency.
- The 'rank_ic' (0.012) is low. Tighten the alpha generation to focus on the strongest component (trend_consistency) while relegating reversal proxies to secondary filtered roles.

## Concrete changes from the parent
1. **Simplified the regime mask to a local price-volume trend filter; replaced multi-macro conditional input with a volume-weighted momentum and volatility-normalized trend persistence measure.** — Complex macro filters (USDRUB, Brent) were adding noise and increasing style correlation without clear alpha payoff; shifting to local market regime dynamics based on volume and price trends improves signal fidelity.
2. **Replaced short-term EMA smoothing with longer-term DECAYLINEAR windows; specifically increased smoothing to focus on structural trend components.** — Higher turnover was severely penalizing fitness; longer decay windows effectively filter out microstructure noise and focus on persistent trend alpha, reducing signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5bcf9b99` | 27 | evolved | +1.2121 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/69e21568.py
+++ child/5bcf9b99.py
@@ -1,47 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, ZSCORE, TS_MAX
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract pricing components for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
-    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # 1. Microstructure: Corwin-Schultz spread (60-day) normalized by ZSCORE
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
-    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())
+    # 1. Idiosyncratic Risk Component: Beta-neutral returns using 252-day estimation window
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Path Quality: Trend persistence normalized by Parkinson volatility to ensure return quality
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
+    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)
+
+    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends while reducing noise from price-only momentum
+    mom_weighted = (c / c.shift(60) - 1) * ZSCORE(vol.rolling(60).mean())
     
-    # 2. Institutional Flow: Abnormal turnover captured via relative ratio
-    abnormal_turnover = ZSCORE(turnover / (TS_MEAN(turnover, 20) + 1e-9))
+    # 4. Regime Mask: Simple local market-volatility filtering instead of macro-conditional noise
+    mkt_ema = EMA(mkt_ret, 60)
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * mkt_ema / mkt_vol)
+
+    # 5. Signal Synthesis: Additive construction focusing on strongest persistent components
+    # Relegating reversal proxies to secondary importance; prioritizing trend consistency and momentum
+    raw_signal = (0.5 * ZSCORE(trend_consistency) + 0.3 * ZSCORE(mom_weighted) + 0.2 * ZSCORE(idiosyncratic_ret))
     
-    # 3. Path Quality: Volatility-normalized trend persistence
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=5).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
+    # 6. Optimized Smoothing: Using longer DECAYLINEAR windows to curb annual signal turnover and fit information horizon
+    # Longer windows stabilize rankings and reduce the turnover regularizer penalty
+    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask
     
-    # 4. Tail Risk/Falling Knife Penalty: Avoid stocks near their 252-day low
-    rolling_max = TS_MAX(c, 252)
-    dist_to_max = (c - rolling_max) / (rolling_max + 1e-9)
-    momentum_filter = 1.0 + 0.5 * RANK(dist_to_max)
-    
-    # 5. Volatility-weighted Market Regime Filter
-    # Use EMA cross but dampen with volatility regime
-    mkt_vol = EMA(mkt_ret.abs(), 60)
-    regime_score = (EMA(mkt_ret, 60) - EMA(mkt_ret, 252)) / (mkt_vol + 1e-9)
-    regime_mask = np.tanh(3.0 * regime_score)
-    
-    # 6. Raw Alpha Construction
-    raw_signal = (-0.3 * cs_spread - 0.3 * abnormal_turnover + 0.2 * RANK(trend_consistency)) * momentum_filter
-    raw_signal = raw_signal * regime_mask
-    
-    # 7. Multi-horizon Signal Blending: Reduced decay windows to 60/120 to optimize turnover
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 120)
-    smoothed_signal = 0.5 * sig_fast + 0.5 * sig_slow
-    
+    # Rank final cross-sectional output
     return RANK(smoothed_signal)
```

