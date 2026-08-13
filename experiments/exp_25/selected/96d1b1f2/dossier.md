# Фактор `96d1b1f2` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core components for factor construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalize volume to cross-sectional comparability
    # Using ZSCORE of volume to ensure it doesn't dominate purely on scale
    vol_rank = ZSCORE(v)

    # 2. Intraday price pressure: (High - Close) captures mean-reversion signals
    # Normalize by price to keep the range stable
    pressure = (h - c) / c.replace(0, 1e-9)
    
    # 3. Raw alpha: Interaction between price exhaustion and normalized volume
    raw_alpha = -1.0 * pressure * vol_rank

    # 4. Market-Neutrality: Residualize against IMOEX to isolate stock-specific signal
    # Using 60-day window to remain responsive but smoother than instantaneous
    beta = REGBETA(raw_alpha, mkt_ret, 60)
    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 5. Stability: Reduce signal turnover via temporal decay
    # 60-bar window aligns with the need to reduce annual turnover below ~10x
    smoothed_alpha = DECAYLINEAR(residual_alpha, 60)

    # Return the cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0326 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0751 | она же до штрафа за оборот |
| `rank_ic` | -0.0148 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.4259 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2581 | RankICIR на окне допуска |
| `sharpe_val` | -0.0314 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1514 | Calmar там же |
| `mdd_val` | +0.5508 | максимальная просадка там же |
| `b2_sharpe` | -0.2936 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0625 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1451 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.9764 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9965 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9874 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a72fdc76`; explore=`32f7d33e`; inspirations=`0b6eb808`, `62ab01e9`

## Why this mutation
The parent factor suffered from extreme turnover and low signal persistence due to its reliance on instantaneous cross-products. By normalizing the liquidity components and applying a 60-bar DECAYLINEAR smoothing mechanism, the signal stability is improved, aligning better with the 126-bar fitness block duration.

## Insights used
- Factor exhibits high signal turnover (275.2) and low rank autocorrelation (0.01). Mutation should introduce decay or smoothing, such as EMA(factor, 5), to reduce churn and stabilize the ranking.
- Target market-neutrality explicitly by residualizing against market returns (m_ret) using REGBETA(ret, mkt_ret, 60) subtraction, as current b2_net_pnl is negative (-0.224).
- Normalize volume by daily turnover or use TS_RANK(v, 60) to ensure the signal is cross-sectionally comparable across liquid stocks.

## Concrete changes from the parent
1. **Implemented cross-sectional normalization for volume and price-pressure components.** — Replacing raw volume with its rank and standardizing price-pressure metrics ensures that the signal remains robust across varying market caps and liquidity regimes.
2. **Introduced market residualization and temporal smoothing.** — Residualizing factor against market returns isolates idiosyncratic alpha, while DECAYLINEAR smoothing (60 bars) significantly reduces turnover from the original excessive levels, improving the net fitness after turnover penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96d1b1f2` | 14 | evolved | +3.0326 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a72fdc76` | 13 | evolved | -0.3350 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a72fdc76.py
+++ child/96d1b1f2.py
@@ -1,43 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, TS_MEAN, EMA, REGBETA
+from helper import RANK, TS_MEAN, REGBETA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
+    # Extract core components for factor construction
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Normalize volume to cross-sectional comparability
+    # Using ZSCORE of volume to ensure it doesn't dominate purely on scale
+    vol_rank = ZSCORE(v)
+
+    # 2. Intraday price pressure: (High - Close) captures mean-reversion signals
+    # Normalize by price to keep the range stable
+    pressure = (h - c) / c.replace(0, 1e-9)
     
-    # 1. Microstructure: Price-Range normalized price pressure
-    # Using (H-L) to normalize for intraday volatility, preventing outlier dominance
-    range_vol = (h - l).replace(0, 1e-9)
-    price_pressure = ((c - vwap) / range_vol).clip(-5, 5)
-    
-    # 2. Volume-based anomaly: Abnormal volume pressure
-    # Focus on liquidity exhaustion events
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
-    liquidity_alpha = price_pressure * abnormal_vol
-    
-    # 3. Overnight component: Gap return
-    # Standard opening gap signal for early-day information diffusion
-    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
-    
-    # 4. Fusion: Combined signal with focus on price-pressure efficiency
-    # Higher weight on liquidity_alpha (price-pressure * vol) for higher RankIC
-    raw_alpha = 0.7 * ZSCORE(liquidity_alpha) + 0.3 * ZSCORE(gap)
-    
-    # 5. Market-Neutralization
-    # Filter beta to isolate idiosyncratic stock alpha component (residualization)
-    beta = REGBETA(raw_alpha, mkt_ret, 250)
+    # 3. Raw alpha: Interaction between price exhaustion and normalized volume
+    raw_alpha = -1.0 * pressure * vol_rank
+
+    # 4. Market-Neutrality: Residualize against IMOEX to isolate stock-specific signal
+    # Using 60-day window to remain responsive but smoother than instantaneous
+    beta = REGBETA(raw_alpha, mkt_ret, 60)
     residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
-    
-    # 6. Smoothing: 30-bar EMA for responsive signal churn
-    # Faster window (30 vs 90) to increase information decay horizon match
-    smoothed_alpha = EMA(residual_alpha, 30)
-    
+
+    # 5. Stability: Reduce signal turnover via temporal decay
+    # 60-bar window aligns with the need to reduce annual turnover below ~10x
+    smoothed_alpha = DECAYLINEAR(residual_alpha, 60)
+
+    # Return the cross-sectional ranking
     return RANK(smoothed_alpha)
```

