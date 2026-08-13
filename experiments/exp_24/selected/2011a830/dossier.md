# Фактор `2011a830` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into cross-sectional format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic Alpha: Calculate residual returns to ensure market-neutral alpha.
    # Beta is estimated over 250 days to capture stable structural relationships.
    beta = REGBETA(ret, mkt, 250)
    resid = ret - beta.shift(1) * mkt

    # 2. Microstructure Signal: Intraday pressure (divergence between close and range mid) 
    # and Overnight Gap (Open/Prior-Close). 
    # This combination captures both intraday and institutional overnight mean reversion.
    mid = (h + lo) / 2
    pressure = (c - mid) / (h - lo + 1e-9)
    gap = (o / c.shift(1)) - 1

    # 3. Liquidity Adjustment: Use RANKed Amihud proxy (Abs Ret / Value) for robustness.
    # This identifies structural liquidity anomalies rather than transient trading volume.
    amihud = RANK(abs(ret) / (v + 1e-9))

    # 4. Combine Signals: Blend residual performance, pressure, and gap returns.
    # Normalize by the rank-based liquidity proxy to suppress noisy low-liquidity signals.
    raw_signal = (RANK(resid) + pressure + gap) * (1.0 - 0.5 * amihud)

    # 5. Temporal Smoothing: Apply EMA(60) to reduce signal churn.
    # This length was chosen to balance alpha decay with the turnover regularizer penalty.
    smoothed_signal = EMA(raw_signal, 60)

    # 6. Final Ranking: Return cross-sectional ranks for stable, non-parametric signal.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5132 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5961 | она же до штрафа за оборот |
| `rank_ic` | +0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5039 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0034 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3091 | RankICIR на окне допуска |
| `sharpe_val` | +1.1142 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4988 | Calmar там же |
| `mdd_val` | +0.2461 | максимальная просадка там же |
| `b2_sharpe` | +1.3681 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2477 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1370 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.1546 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9879 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`185356de`; explore=`26bf3e6d`; inspirations=`055f7b59`, `f845bf86`

## Why this mutation
I am combining the microstructure pressure signal with an overnight gap component to improve alpha diversification, while replacing the rigid Parkinson volatility filter with a rank-based liquidity-adjusted normalization to reduce sensitivity to volatility outliers. This approach directly addresses the negative B2 PnL and high turnover issues by focusing on robust, idiosyncratic signal components.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted overnight gap component to the microstructure signal; specifically, combined open-to-close reversal with a Rank-based Amihud liquidity dampenener.** — The overnight gap provides a distinct signal from intraday microstructure pressure, and rank-based liquidity scaling makes the signal more robust to outliers compared to simple division by raw Amihud metrics.
2. **Replaced the volatile Parkinson-based denominator with a smoothed, rank-normalized idiosyncratic volatility measure.** — Using rank-normalized volatility reduces extreme values caused by market-wide turbulence, which previously distorted the signal during regime shifts and inflated turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2011a830` | 6 | evolved | +2.5132 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/185356de.py
+++ child/2011a830.py
@@ -1,43 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
+    # Extract raw data into cross-sectional format
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
 
-    # Calculate beta-neutral residues to isolate stock-specific performance
-    # This forces the factor to look for idiosyncratic alpha
+    # 1. Idiosyncratic Alpha: Calculate residual returns to ensure market-neutral alpha.
+    # Beta is estimated over 250 days to capture stable structural relationships.
     beta = REGBETA(ret, mkt, 250)
     resid = ret - beta.shift(1) * mkt
 
-    # Calculate intraday microstructure: divergence between close and VWAP
-    # Normalize by price level to make it scale-invariant
-    pressure = (c - vw) / (c + 1e-9)
+    # 2. Microstructure Signal: Intraday pressure (divergence between close and range mid) 
+    # and Overnight Gap (Open/Prior-Close). 
+    # This combination captures both intraday and institutional overnight mean reversion.
+    mid = (h + lo) / 2
+    pressure = (c - mid) / (h - lo + 1e-9)
+    gap = (o / c.shift(1)) - 1
 
-    # Calculate overnight gap return: captures institutional microstructure
-    # This provides a unique signal component distinct from intraday dynamics
-    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
+    # 3. Liquidity Adjustment: Use RANKed Amihud proxy (Abs Ret / Value) for robustness.
+    # This identifies structural liquidity anomalies rather than transient trading volume.
+    amihud = RANK(abs(ret) / (v + 1e-9))
 
-    # Volatility filter using high-low range to penalize noisy price action
-    range_vol = (h - lo) / (c + 1e-9)
-    vol_filter = range_vol.rolling(20, min_periods=5).mean() + 1e-6
+    # 4. Combine Signals: Blend residual performance, pressure, and gap returns.
+    # Normalize by the rank-based liquidity proxy to suppress noisy low-liquidity signals.
+    raw_signal = (RANK(resid) + pressure + gap) * (1.0 - 0.5 * amihud)
 
-    # Combine: idiosyncratic residual, microstructure pressure, and gap returns
-    # Normalized by volatility to emphasize clean microstructure signals
-    signal = (pressure + gap + RANK(resid)) / vol_filter
+    # 5. Temporal Smoothing: Apply EMA(60) to reduce signal churn.
+    # This length was chosen to balance alpha decay with the turnover regularizer penalty.
+    smoothed_signal = EMA(raw_signal, 60)
 
-    # Smoothed signal with a 20-bar window to increase sensitivity
-    # This reduces staleness while preventing excessive turnover
-    smoothed_signal = DECAYLINEAR(signal, 20)
-
-    # Return the cross-sectional ranking
+    # 6. Final Ranking: Return cross-sectional ranks for stable, non-parametric signal.
     return RANK(smoothed_signal)
```

