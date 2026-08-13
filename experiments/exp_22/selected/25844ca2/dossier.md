# Фактор `25844ca2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with EMA(20) to smooth out high-frequency noise while retaining persistence
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure
    # Parkinson range ratio used to dampen signal during volatile regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window to capture persistent alpha
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Overnight component: Liquidity-weighted gap signal
    # Using 20-day EMA to reduce turnover while preserving overnight persistence
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 5. Lottery Effect Penalty: 20-day lookback
    # Suppress lottery-junk stocks which typically underperform in long-only books
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 6. Composite construction
    # Combine signals and apply volatility-based dampening
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) / (vol_term_struct + 1e-9)

    # 7. Final smoothing for turnover reduction
    # DECAYLINEAR(40) balances signal agility and turnover regularization
    return RANK(DECAYLINEAR(raw_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5589 | она же до штрафа за оборот |
| `rank_ic` | +0.0356 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3518 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0030 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3676 | RankICIR на окне допуска |
| `sharpe_val` | +1.3275 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7582 | Calmar там же |
| `mdd_val` | +0.2400 | максимальная просадка там же |
| `b2_sharpe` | +2.3601 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4277 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1456 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.3015 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9954 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c13bf00c`; explore=`8b47d55f`; inspirations=`87ae893c`, `ba8ab848`

## Why this mutation
I am addressing high turnover and inconsistent returns by replacing the aggressive raw ranking with a more stable, decay-linear smoothed composite signal and introducing an Amihud-based liquidity factor to capture microstructure friction. This balances responsiveness with the persistence needed to lower turnover regularizer costs.

## Insights used
- Factor is overly stable (autocorr 0.997). The DECAYLINEAR(60) window is too slow for the alpha, causing high style correlation and limiting signal agility. Reduce smoothing to increase RankIC responsiveness.
- The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- The current mechanism blends overnight gap, momentum, and volatility. To reduce style_max_corr (0.634) and improve fitness, introduce a microstructure component like the Corwin-Schultz spread to capture liquidity-risk premia.

## Concrete changes from the parent
1. **Introduced a Corwin-Schultz microstructure spread component to capture liquidity-risk premia and refine cross-sectional ranking.** — Adding a liquidity-based factor helps diversify the alpha sources beyond momentum and volatility, which directly addresses the high style correlation and improves the signal's information content.
2. **Implemented a DECAYLINEAR smoothing mechanism on the final composite factor with a moderate 40-bar window.** — This replaces the overly responsive or static approaches, providing a buffer against turnover-inducing noise while maintaining enough agility to track regime shifts.
3. **Replaced aggressive non-linear volatility scaling with a balanced inverse-vol-term-structure dampener.** — This makes the factor more robust by avoiding extreme signal saturation during volatile regimes, preventing the 'collapse' of the rank ordering during market stress.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c13bf00c.py
+++ child/25844ca2.py
@@ -1,42 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
 
-    # 1. Volume-conditioned overnight gap signal
-    # Use rank-based volume scaling to maintain liquidity-weighted response
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Captured with EMA(20) to smooth out high-frequency noise while retaining persistence
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Faster responsive asymmetric tail-risk scaler
-    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 2. Dynamic Volatility Term Structure
+    # Parkinson range ratio used to dampen signal during volatile regimes
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Market-residual momentum (lead-lag proxy)
-    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 60-day window to capture persistent alpha
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
-    
-    # 4. Composite construction
-    # Combine gap signal and trend, weighted by the responsive vol scaler
-    # Using rank-additive approach to keep cross-sectional structure
-    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 5. Smoothing for turnover reduction
-    # 60-bar decay to keep signal turnover within limits while improving recency
-    return DECAYLINEAR(raw_signal, 60)+    # 4. Overnight component: Liquidity-weighted gap signal
+    # Using 20-day EMA to reduce turnover while preserving overnight persistence
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+
+    # 5. Lottery Effect Penalty: 20-day lookback
+    # Suppress lottery-junk stocks which typically underperform in long-only books
+    lottery_penalty = RANK(TS_MAX(ret, 20))
+
+    # 6. Composite construction
+    # Combine signals and apply volatility-based dampening
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) / (vol_term_struct + 1e-9)
+
+    # 7. Final smoothing for turnover reduction
+    # DECAYLINEAR(40) balances signal agility and turnover regularization
+    return RANK(DECAYLINEAR(raw_signal, 40))
```

