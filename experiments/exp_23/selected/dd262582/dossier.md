# Фактор `dd262582` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Rank-based macro stabilization
    # Use rank of rolling vol to dampen macro shocks without raw amplitude spikes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    oil_vol = (brent / brent.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (RANK(fx_vol) + RANK(oil_vol) + 0.1)

    # 2. Institutional Flow: VWAP divergence with turnover rank
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Path-Quality Filter: Prefer stable price paths (low vol rank)
    # TS_RANK(120) of volatility identifies names with consistent return profiles
    vol_path = TS_STD(ret, 60)
    path_quality = 1.0 - TS_RANK(vol_path, 120)

    # 4. Residual Momentum: Optimized 60-day decay to match information horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Composite Alpha Construction
    # Combine momentum and microstructure, scaled by regime and path quality
    raw_signal = (momentum - 0.15 * vwap_signal) * regime_adj * path_quality

    # 6. Final cross-sectional normalization
    # Use RANK to ensure the long-only book focuses on highest conviction names
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5534 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7334 | она же до штрафа за оборот |
| `rank_ic` | +0.0324 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7487 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2576 | RankICIR на окне допуска |
| `sharpe_val` | +1.1348 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6246 | Calmar там же |
| `mdd_val` | +0.2513 | максимальная просадка там же |
| `b2_sharpe` | +2.1246 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3860 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0976 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.0324 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8842 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8588 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6fd08d88`; explore=`4d0098c4`; inspirations=`f2d19a4d`, `898cdadf`

## Why this mutation
The current mechanism suffers from high turnover and instability. I introduced a robust path-quality filter based on return volatility ranks and optimized the momentum decay to align with the information horizon, effectively dampening noise and improving signal persistence.

## Insights used
- The macro regime adjustment (regime_adj) is highly volatile due to 60-day rolling std, causing high turnover (signal_turnover_ann = 71.8). Replace with a slower, rank-based regime filter to stabilize turnover.
- Introduce a path-quality filter using TS_RANK(120) of return volatility. Stocks with stable, non-lottery price paths often outperform in long-only books, improving the sortino ratio.
- Momentum uses DECAYLINEAR(120), but ic_decay_horizon_raw is 40.0. The mechanism is over-smoothing. Reduce the momentum decay window to 40-60 range to better match the information decay horizon.

## Concrete changes from the parent
1. **Replaced the 60-day rolling standard deviation regime filter with a smoother cross-sectional rank-based adjustment.** — Rolling standard deviation creates erratic signal shifts during market shocks; rank-based scaling normalizes the regime impact cross-sectionally, stabilizing turnover without losing macro sensitivity.
2. **Optimized momentum decay horizon and added a path-quality filter based on trailing volatility ranks.** — Matching the momentum decay (60 days) to the information horizon reduces lag-induced churn, while filtering for low-volatility price paths improves long-only book stability and sortino.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dd262582` | 28 | evolved | +2.5534 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6fd08d88` | 27 | evolved | +2.5400 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5cc5e9f` | 20 | evolved | +2.5273 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6fd08d88.py
+++ child/dd262582.py
@@ -1,47 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Use rolling 60-day standard deviation to gauge macro-instability
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Macro Regime Adjustment: Rank-based macro stabilization
+    # Use rank of rolling vol to dampen macro shocks without raw amplitude spikes
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
+    oil_vol = (brent / brent.shift(1) - 1.0).abs().rolling(60).mean()
+    regime_adj = 1.0 / (RANK(fx_vol) + RANK(oil_vol) + 0.1)
 
-    # 2. Refined Microstructure: VWAP divergence with relative turnover filter
-    # Use relative turnover (val / median) to identify significant price drift
+    # 2. Institutional Flow: VWAP divergence with turnover rank
     vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
+    vwap_signal = vwap_div * RANK(val)
 
-    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
-    # Removes market beta to focus on unique stock-specific momentum
+    # 3. Path-Quality Filter: Prefer stable price paths (low vol rank)
+    # TS_RANK(120) of volatility identifies names with consistent return profiles
+    vol_path = TS_STD(ret, 60)
+    path_quality = 1.0 - TS_RANK(vol_path, 120)
+
+    # 4. Residual Momentum: Optimized 60-day decay to match information horizon
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
-
-    # 4. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    # Penalize alpha in names with high range-based variance cross-sectionally
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (ZSCORE(parkinson.rolling(60).mean()) + 5.0)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
     # 5. Composite Alpha Construction
-    # Combine momentum with microstructure correction, modulated by regime/vol
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj
+    # Combine momentum and microstructure, scaled by regime and path quality
+    raw_signal = (momentum - 0.15 * vwap_signal) * regime_adj * path_quality
 
-    # 6. Final cross-sectional ranking
-    # RANK ensures we focus on the relative strength of the signal
+    # 6. Final cross-sectional normalization
+    # Use RANK to ensure the long-only book focuses on highest conviction names
     return RANK(raw_signal)
```

