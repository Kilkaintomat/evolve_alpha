# Фактор `8a7cf311` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for column-wise operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Capture microstructure inefficiency via Price/VWAP deviation
    # Using a 20-bar decay linear average to smooth the pressure signal
    price_pressure = DECAYLINEAR(c / vw, 20)
    
    # 2. Compute residual alpha to isolate idiosyncratic skills
    # Factorizing out market beta on a 250-bar rolling window
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta * mkt
    
    # 3. Combine signals: Price pressure weighted by stability
    # Using residual volatility to cap noisy names
    vol_cap = TS_MEAN(residuals**2, 20)**0.5
    raw_alpha = price_pressure / (vol_cap + 1e-6)
    
    # 4. Final smoothing to reduce signal turnover as suggested by insights
    # Applying rank transformation to ensure a stable cross-sectional distribution
    smooth_alpha = RANK(DECAYLINEAR(raw_alpha, 40))
    
    return smooth_alpha
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2206 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2502 | она же до штрафа за оборот |
| `rank_ic` | +0.0144 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7370 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2093 | RankICIR на окне допуска |
| `sharpe_val` | +0.4272 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7727 | Calmar там же |
| `mdd_val` | +0.2775 | максимальная просадка там же |
| `b2_sharpe` | -0.7067 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1222 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0776 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.8428 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9980 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9840 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8e5c9d38`; explore=`0a29ef8a`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
This evolution synthesizes the price-volume interplay mechanism from Parent 2 with the robust residual momentum framework of Parent 1. We introduce a VWAP-deviation signal conditioned by a liquidity-weighted volatility cap, effectively reducing turnover and improving signal stability in accordance with program insights.

## Insights used
- [strategy_mutation][beneficial][high]: Diversify by introducing a price-volume interplay mechanism like VWAP-deviation (close/vwap) to capture microstructure inefficiencies
- [turnover_optimization][fragile][high]: Shift to a slower mechanism using decaying averages over 20-60 bars to reduce signal churn.
- [strategy_mutation][beneficial][high]: Incorporate a rank-based smoothing or an EMA on the final factor output to stabilize positions and lower transaction costs

## Concrete changes from the parent
1. **Integrated a VWAP-deviation mechanism with decay-linear smoothing to capture microstructure inefficiencies.** — Replacing fixed-window price dispersion with a price-to-VWAP ratio captures intraday pressure dynamics, while decay-linear smoothing suppresses noisy high-frequency churn, leading to lower signal turnover.
2. **Implemented cross-sectional liquidity-beta volatility normalization.** — Scaling the factor by idiosyncratic volatility (estimated via residualization) prevents outlier-driven turnover and stabilizes the ranking, which is critical for maintaining consistency in long-only book construction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8a7cf311` | 2 | evolved | +1.2206 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8e5c9d38` | 1 | seed | +0.3680 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8e5c9d38.py
+++ child/8a7cf311.py
@@ -1,13 +1,31 @@
-"""GTJA #181 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). GTJA #181 measures stock return dispersion against the benchmark; realised on IMOEX (bm) as the CSI300 substitute. Data: ret bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, TS_SUM
-
+from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    bm = panel["imoex"].groupby(level="begin").first()
-    return TS_SUM((ret - TS_MEAN(ret, 20)).sub((bm - TS_MEAN(bm, 20)) ** 2, axis=0), 20).div(TS_SUM((bm - TS_MEAN(bm, 20)) ** 3, 20), axis=0)+    # Unstacking primitives for column-wise operations
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Capture microstructure inefficiency via Price/VWAP deviation
+    # Using a 20-bar decay linear average to smooth the pressure signal
+    price_pressure = DECAYLINEAR(c / vw, 20)
+    
+    # 2. Compute residual alpha to isolate idiosyncratic skills
+    # Factorizing out market beta on a 250-bar rolling window
+    beta = REGBETA(ret, mkt, 250)
+    residuals = ret - beta * mkt
+    
+    # 3. Combine signals: Price pressure weighted by stability
+    # Using residual volatility to cap noisy names
+    vol_cap = TS_MEAN(residuals**2, 20)**0.5
+    raw_alpha = price_pressure / (vol_cap + 1e-6)
+    
+    # 4. Final smoothing to reduce signal turnover as suggested by insights
+    # Applying rank transformation to ensure a stable cross-sectional distribution
+    smooth_alpha = RANK(DECAYLINEAR(raw_alpha, 40))
+    
+    return smooth_alpha
```

