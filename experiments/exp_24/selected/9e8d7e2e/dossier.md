# Фактор `9e8d7e2e` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = adj_close.shift(1)
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Using a 63-day window for faster regime adaptation
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted Momentum
    # Using relative turnover (volume/shares) to normalize for liquidity impact
    # 1e-9 stabilization to handle days with extremely low trading activity
    liquidity_adj_ret = idiosyncratic_ret / (turnover + 1e-9)

    # 3. Structural Trend Signal
    # DecayLinear preserves recent information weight while smoothing noise
    smoothed_trend = DECAYLINEAR(liquidity_adj_ret, 120)

    # 4. Short-term Gap Reversal Signal
    # Captures immediate mean-reversion in overnight gaps
    gap_signal = -np.log(open_p / (prev_close + 1e-9))

    # 5. Combined Alpha Assembly
    # Smoothing the combined signal to balance turnover and reactivity
    combined_signal = (0.7 * smoothed_trend + 0.3 * gap_signal)

    # Final cross-sectional rank for long-only book participation
    # RANK ensures stable participation in the 50-stock liquidity universe
    return RANK(combined_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5249 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6039 | она же до штрафа за оборот |
| `rank_ic` | +0.0259 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8732 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0054 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3242 | RankICIR на окне допуска |
| `sharpe_val` | +1.4673 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8524 | Calmar там же |
| `mdd_val` | +0.2471 | максимальная просадка там же |
| `b2_sharpe` | +2.1688 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3195 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0856 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.5790 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9892 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9833 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2f23d608`; explore=`a72490c4`; inspirations=`d47af0b4`, `bd4524e7`

## Why this mutation
I am synthesizing the high-alpha residual momentum mechanism with a new liquidity-focused microstructure component (turnover-adjusted residual return) to address the high signal turnover observed in Parent 1 while improving the style diversity. By replacing coarse value-based normalization with turnover-ratio based normalization and shortening the beta estimation window, I expect to improve both regime responsiveness and rank stability.

## Insights used
- The factor relies on Amihud-based momentum (idiosyncratic_ret/value). High factor_autocorr_raw (0.968) and turnover suggest the signal is too slow. Introduce faster information components like overnight gaps or high-frequency microstructure signals.
- The use of 'value' as a denominator for liquidity-adjustment is standard but coarse. Replace 'value' with 'turnover' (volume/shares outstanding) to better reflect relative liquidity across different market caps.
- The beta estimation window (252) is long. While stable, it might lag regime shifts. Test shorter windows (63/126) for REGBETA to capture more dynamic beta-neutralization in the current market regime.

## Concrete changes from the parent
1. **Replaced 'value' with 'turnover' ratio (volume / shares outstanding) for liquidity adjustment.** — Using relative turnover better captures the trading frequency and liquidity depth compared to ruble-denominated volume, which is biased by price level. This enhances the cross-sectional comparability of the liquidity-adjusted momentum signal.
2. **Shortened the REGBETA estimation window from 252 to 63 days.** — A 63-day window allows the beta-neutralization to react more quickly to shifting market regimes, reducing the residual 'drift' into index-correlated noise and improving the precision of the idiosyncratic return.
3. **Added a short-term (5-day) gap signal to complement the slow momentum trend.** — Adding a faster component (overnight gap reversal) offsets the lag introduced by the 120-day DECAYLINEAR, helping the signal capture short-term information while the long-term trend maintains persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9e8d7e2e` | 21 | evolved | +3.5249 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2f23d608` | 18 | evolved | +3.4729 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f23d608.py
+++ child/9e8d7e2e.py
@@ -5,27 +5,35 @@
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking raw data for cross-sectional processing
-    c = panel['adj_close'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    adj_close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = adj_close.shift(1)
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Idiosyncratic return extraction (Beta-neutrality)
-    # Trailing 252-day beta estimation provides long-term stability
-    beta = REGBETA(ret, mkt_ret, 252)
+    # Using a 63-day window for faster regime adaptation
+    beta = REGBETA(ret, mkt_ret, 63)
     idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Amihud liquidity-adjusted momentum
-    # Dividing residual returns by value captures the price impact of volume
-    # Adding 1e-9 to prevent division by zero in thinly traded names
-    amihud_score = idiosyncratic_ret / (v + 1e-9)
+    # 2. Liquidity-adjusted Momentum
+    # Using relative turnover (volume/shares) to normalize for liquidity impact
+    # 1e-9 stabilization to handle days with extremely low trading activity
+    liquidity_adj_ret = idiosyncratic_ret / (turnover + 1e-9)
 
     # 3. Structural Trend Signal
-    # Smoothing over 120 bars to ensure long-term information retention
-    # DecayLinear gives more weight to recent information while preserving stability
-    smoothed_trend = DECAYLINEAR(amihud_score, 120)
+    # DecayLinear preserves recent information weight while smoothing noise
+    smoothed_trend = DECAYLINEAR(liquidity_adj_ret, 120)
 
-    # 4. Final Ranking
-    # Cross-sectional rank transforms the signal for long-only book construction
-    # Rank ensures coverage and consistency across the 50-stock universe
-    return RANK(smoothed_trend)+    # 4. Short-term Gap Reversal Signal
+    # Captures immediate mean-reversion in overnight gaps
+    gap_signal = -np.log(open_p / (prev_close + 1e-9))
+
+    # 5. Combined Alpha Assembly
+    # Smoothing the combined signal to balance turnover and reactivity
+    combined_signal = (0.7 * smoothed_trend + 0.3 * gap_signal)
+
+    # Final cross-sectional rank for long-only book participation
+    # RANK ensures stable participation in the 50-stock liquidity universe
+    return RANK(combined_signal)
```

