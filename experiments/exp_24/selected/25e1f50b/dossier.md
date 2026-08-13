# Фактор `25e1f50b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide frames
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure signal: VWAP deviation captures temporary price distortions
    # Deviation normalized by 1e-9 to prevent division by zero in illiquid names
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-pressure adjustment: Normalize by 60-day relative volume to identify liquidity events
    # High relative volume indicates abnormal trading activity which often signals turning points
    rel_vol = vol / TS_MEAN(vol, 60)
    signal = vwap_dev * rel_vol

    # 3. Lottery-effect filter: penalize stocks with high MAX daily returns in the short term
    # This filter removes volatile 'lottery' stocks that typically underperform in the long run
    max_ret = TS_MAX(ret, 5)
    signal = signal - (0.5 * RANK(max_ret))

    # 4. Smoothing: EMA 60-day window reduces signal churn and noise
    # This stabilizes the ranking and keeps turnover within the 10x range target
    smoothed = EMA(signal, 60)

    # 5. Final ranking: produce cross-sectional factor for the long-only book
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6161 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5652 | она же до штрафа за оборот |
| `rank_ic` | +0.0024 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7965 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1321 | RankICIR на окне допуска |
| `sharpe_val` | -0.0120 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3554 | Calmar там же |
| `mdd_val` | +0.3445 | максимальная просадка там же |
| `b2_sharpe` | -2.1074 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3165 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0187 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.3757 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9946 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`5a692d08`; inspirations=`ba9fc6d1`, `a8311b1a`

## Why this mutation
I integrated a microstructure-based VWAP deviation signal with a lottery-effect filter (MAX return) to address momentum crowding and low-liquidity junk, replacing the rigid USDRUB trend logic with a robust volatility-normalized signal. The design reduces turnover through a 60-day smoothing window and improves alpha by focusing on transient liquidity anomalies rather than pure price momentum.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a non-momentum mechanism like volume-price interaction or microstructure.
- [turnover_optimization][harmful][high]: Increase smoothing window from 20 to 60 to reduce churn.
- [strategy_mutation][beneficial][high]: Combine the current VWAP-based signal with a negative weight on TS_MAX(ret, 5) to filter out volatile, high-return junk stocks.

## Concrete changes from the parent
1. **Implemented a microstructure-focused VWAP-deviation signal normalized by trailing volume pressure.** — Moving from raw price trends to VWAP-deviation captures microstructure frictions and short-term mean reversion, which are independent of the momentum factors that have saturated the archive.
2. **Added a 'lottery-effect' filter using negative weight on the 5-day rolling maximum return.** — Filtering out stocks with extreme positive returns (lottery tickets) improves the quality of the long-only portfolio, as these stocks are often high-volatility junk that underperform risk-adjusted expectations.
3. **Increased smoothing from 20 to 60 days using EMA to reduce signal turnover.** — High turnover incurs costs and regularizer penalties; a 60-bar window aligns with the target rank autocorrelation to keep turnover sustainable while maintaining information decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `25e1f50b` | 3 | evolved | -0.6161 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26767fd3.py
+++ child/25e1f50b.py
@@ -1,11 +1,31 @@
-"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import TS_MEAN, RANK, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(c, 20)+    # Extract raw data into wide frames
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Microstructure signal: VWAP deviation captures temporary price distortions
+    # Deviation normalized by 1e-9 to prevent division by zero in illiquid names
+    vwap_dev = (c - vwap) / (vwap + 1e-9)
+
+    # 2. Volume-pressure adjustment: Normalize by 60-day relative volume to identify liquidity events
+    # High relative volume indicates abnormal trading activity which often signals turning points
+    rel_vol = vol / TS_MEAN(vol, 60)
+    signal = vwap_dev * rel_vol
+
+    # 3. Lottery-effect filter: penalize stocks with high MAX daily returns in the short term
+    # This filter removes volatile 'lottery' stocks that typically underperform in the long run
+    max_ret = TS_MAX(ret, 5)
+    signal = signal - (0.5 * RANK(max_ret))
+
+    # 4. Smoothing: EMA 60-day window reduces signal churn and noise
+    # This stabilizes the ranking and keeps turnover within the 10x range target
+    smoothed = EMA(signal, 60)
+
+    # 5. Final ranking: produce cross-sectional factor for the long-only book
+    return RANK(smoothed)
```

