# Фактор `59d52e8c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for returns and mkt_ret for market neutralization
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate beta-residual momentum over a 60-day window
    # This isolates stock-specific momentum from market beta
    beta = REGBETA(ret, mkt_ret, 60)
    res = ret - beta * mkt_ret
    mom = EMA(res, 60)
    
    # Normalize by turnover ratio to favor liquid, stable momentum trends
    # This scales out idiosyncratic volatility spikes
    turnover = panel['turnover'].unstack('secid')
    vol_avg = EMA(turnover, 60).replace(0.0, np.nan)
    liq_adj_mom = mom / vol_avg
    
    # Apply cross-sectional rank normalization per bar for stability
    rank_mom = RANK(liq_adj_mom)
    
    # Use DECAYLINEAR to smooth the factor over 40 days
    # This addresses the high turnover and autocorrelation observed in the parent
    final_factor = DECAYLINEAR(rank_mom, 40)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6550 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6857 | она же до штрафа за оборот |
| `rank_ic` | +0.0269 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1994 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2081 | RankICIR на окне допуска |
| `sharpe_val` | +0.6398 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8689 | Calmar там же |
| `mdd_val` | +0.3177 | максимальная просадка там же |
| `b2_sharpe` | +1.9402 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3025 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0873 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.2501 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`26662550`; inspirations=`d6dca84c`, `8fefb0b8`

## Why this mutation
I am shifting the focus from high-turnover microstructure correlations to a smoother, liquidity-adjusted idiosyncratic momentum signal. This preserves the predictive intent of the volume-price interplay while using a 60-day window and DECAYLINEAR smoothing to dramatically lower turnover and improve Sharpe ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_regularization][beneficial][medium]
- [mechanism_discovery][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 6-day rank correlation with a 60-day idiosyncratic momentum signal using REGBETA.** — Moving from high-frequency microstructure correlation to a longer-term idiosyncratic residual signal reduces turnover and suppresses noise, directly addressing the low Martin recency and high turnover penalty observed in the parent.
2. **Implemented DECAYLINEAR smoothing on the final factor output.** — Applying temporal smoothing reduces factor autocorrelation and annual turnover, effectively managing the turnover regularizer and improving the long-term stability of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `59d52e8c` | 3 | evolved | +2.6550 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0cdffd80` | 2 | evolved | +0.9849 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a3b654bd` | 1 | seed | +1.4113 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0cdffd80.py
+++ child/59d52e8c.py
@@ -1,31 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA
+from helper import RANK, DECAYLINEAR, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
+    # Use adj_close for returns and mkt_ret for market neutralization
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Calculate abnormal volume: current volume relative to 60-day trend
-    # This captures sudden institutional flow shocks rather than absolute scale
-    v_ema = EMA(v, 60)
-    abnormal_v = v / v_ema.replace(0.0, np.nan)
+    # Calculate beta-residual momentum over a 60-day window
+    # This isolates stock-specific momentum from market beta
+    beta = REGBETA(ret, mkt_ret, 60)
+    res = ret - beta * mkt_ret
+    mom = EMA(res, 60)
     
-    # Calculate 12-day price channel normalization to bound inputs
-    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 12)) / rng
+    # Normalize by turnover ratio to favor liquid, stable momentum trends
+    # This scales out idiosyncratic volatility spikes
+    turnover = panel['turnover'].unstack('secid')
+    vol_avg = EMA(turnover, 60).replace(0.0, np.nan)
+    liq_adj_mom = mom / vol_avg
     
-    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
-    # 6-day window to remain responsive to short-term microstructure shifts
-    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
+    # Apply cross-sectional rank normalization per bar for stability
+    rank_mom = RANK(liq_adj_mom)
     
-    # Apply EMA decay to the resulting cross-sectional ranks
-    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
-    # EMA is used to give more weight to recent days while preserving history
-    final_factor = EMA(raw_signal, 20)
+    # Use DECAYLINEAR to smooth the factor over 40 days
+    # This addresses the high turnover and autocorrelation observed in the parent
+    final_factor = DECAYLINEAR(rank_mom, 40)
     
     return final_factor
```

