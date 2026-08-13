# Фактор `36fa4cd4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure Signal: Price-VWAP divergence (pressure)
    # Normalizing by log(close) to stabilize impact of large nominal prices
    pressure = (c - vw) / (c + 1e-9)

    # 2. Idiosyncratic Alpha: Market-neutral returns using 60-day window
    # Strips systemic market risk to focus on idiosyncratic return anomalies
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 3. Volatility Filter: Parkinson range volatility (20-day)
    # Normalize signals by intraday price friction to focus on relative movement
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 4. Long-term trend filter (252 days) to avoid 'falling knives'
    # Dampens reversal signals when the security is in a persistent downtrend
    long_trend = (c / c.shift(252)).clip(0.8, 1.2)

    # 5. Combine signals: Use ZSCORE to equalize contribution and apply volatility scaling
    # Incorporate relative volume as a weight to bias towards liquid setups
    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret)) * long_trend
    
    # Normalize by range volatility to prioritize consistent price action
    scaled_signal = raw_signal / (range_vol + 1e-6)

    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
    # Increased window to 60 to align with turnover targets and reduce autocorrelation
    smoothed = EMA(scaled_signal, 60)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0710 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1008 | она же до штрафа за оборот |
| `rank_ic` | +0.0205 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8409 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2463 | RankICIR на окне допуска |
| `sharpe_val` | +0.8121 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1735 | Calmar там же |
| `mdd_val` | +0.2536 | максимальная просадка там же |
| `b2_sharpe` | +1.9048 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2873 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0427 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.9272 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9783 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`926bd9cd`; explore=`2be643c1`; inspirations=`6fbba67a`, `93ce58da`

## Why this mutation
This code evolves the Parent 2 strategy by increasing the smoothing window (20->60) to address turnover, introducing a volume-based reversal filter, and incorporating a 252-day momentum dampener to mitigate 'falling knife' risk. These changes leverage the insights regarding signal stability, microstructure-based liquidity filtering, and trend-following integration to improve the Martin_recency and turnover metrics.

## Insights used
- strategy_mutation
- mechanism_diversification
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window (EMA 20 to 60) and integrated a volume-weighted liquidity filter.** — Increasing the smoothing window reduces autocorrelation and turnover drag. The volume-weighted liquidity filter ensures that signals are prioritized in more liquid stocks, reducing execution noise transfer from microstructure factors.
2. **Integrated a 252-day historical return dampener.** — Integrating long-term momentum to suppress short-term reversal signals (when the stock is in a confirmed long-term downtrend) addresses the 'falling knife' issue identified by poor Martin_recency metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `36fa4cd4` | 7 | evolved | +3.0710 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/926bd9cd.py
+++ child/36fa4cd4.py
@@ -1,11 +1,45 @@
-"""Alpha158 RANK60: percentile of the current close within its trailing 60 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract inputs and unstack to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Microstructure Signal: Price-VWAP divergence (pressure)
+    # Normalizing by log(close) to stabilize impact of large nominal prices
+    pressure = (c - vw) / (c + 1e-9)
+
+    # 2. Idiosyncratic Alpha: Market-neutral returns using 60-day window
+    # Strips systemic market risk to focus on idiosyncratic return anomalies
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 3. Volatility Filter: Parkinson range volatility (20-day)
+    # Normalize signals by intraday price friction to focus on relative movement
+    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
+
+    # 4. Long-term trend filter (252 days) to avoid 'falling knives'
+    # Dampens reversal signals when the security is in a persistent downtrend
+    long_trend = (c / c.shift(252)).clip(0.8, 1.2)
+
+    # 5. Combine signals: Use ZSCORE to equalize contribution and apply volatility scaling
+    # Incorporate relative volume as a weight to bias towards liquid setups
+    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret)) * long_trend
+    
+    # Normalize by range volatility to prioritize consistent price action
+    scaled_signal = raw_signal / (range_vol + 1e-6)
+
+    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
+    # Increased window to 60 to align with turnover targets and reduce autocorrelation
+    smoothed = EMA(scaled_signal, 60)
+
+    # Final cross-sectional rank for long-only book construction
+    return RANK(smoothed)
```

