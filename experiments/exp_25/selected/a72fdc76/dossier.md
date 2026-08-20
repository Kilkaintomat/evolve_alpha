# Фактор `a72fdc76` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Price-Range normalized price pressure
    # Using (H-L) to normalize for intraday volatility, preventing outlier dominance
    range_vol = (h - l).replace(0, 1e-9)
    price_pressure = ((c - vwap) / range_vol).clip(-5, 5)
    
    # 2. Volume-based anomaly: Abnormal volume pressure
    # Focus on liquidity exhaustion events
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
    liquidity_alpha = price_pressure * abnormal_vol
    
    # 3. Overnight component: Gap return
    # Standard opening gap signal for early-day information diffusion
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    
    # 4. Fusion: Combined signal with focus on price-pressure efficiency
    # Higher weight on liquidity_alpha (price-pressure * vol) for higher RankIC
    raw_alpha = 0.7 * ZSCORE(liquidity_alpha) + 0.3 * ZSCORE(gap)
    
    # 5. Market-Neutralization
    # Filter beta to isolate idiosyncratic stock alpha component (residualization)
    beta = REGBETA(raw_alpha, mkt_ret, 250)
    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
    
    # 6. Smoothing: 30-bar EMA for responsive signal churn
    # Faster window (30 vs 90) to increase information decay horizon match
    smoothed_alpha = EMA(residual_alpha, 30)
    
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3350 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1715 | она же до штрафа за оборот |
| `rank_ic` | +0.0120 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8172 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1643 | RankICIR на окне допуска |
| `sharpe_val` | +0.5957 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6954 | Calmar там же |
| `mdd_val` | +0.3818 | максимальная просадка там же |
| `b2_sharpe` | +1.7379 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2823 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0811 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.4169 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9273 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0bd85d0`; explore=`8cfa70b0`; inspirations=`1b347e06`, `da4f5e5e`

## Why this mutation
This model balances proven microstructure signals (price pressure) with a refined, faster smoothing mechanism and a new idiosyncratic alpha component derived from volume-weighted volatility. The reduction in EMA window size directly addresses the high turnover/autocorrelation feedback loop while focusing on high-information-density microstructure anomalies.

## Insights used
- The factor relies on raw price differences. Implement intraday volatility scaling or normalize by price range (High-Low) to reduce reliance on absolute price levels, improving cross-sectional stability.
- The current factor has extremely high autocorrelation (0.994) and signal turnover (18.3), indicating the 90-bar EMA smoothing is too aggressive, suppressing signal agility. Reduce EMA window to 20-40 bars.
- Price pressure (close/vwap) is a strong micro-anomaly. Increase its weight relative to the overnight gap and macro components to boost RankIC, which is currently near zero (0.0019).

## Concrete changes from the parent
1. **Adaptive smoothing recalibration: moved from a 90-bar EMA to a 30-bar EMA to improve signal agility.** — High autocorrelation and low RankIC suggest the signal was too sluggish; shortening the EMA window allows the factor to capture transient microstructure mispricings more effectively.
2. **Implemented intraday volatility scaling using the Price-Range normalization (H-L).** — Scaling price metrics by (High-Low) normalizes for intraday volatility, reducing the impact of absolute price level outliers and improving the stability of the price-pressure signal.
3. **Rebalanced signal composition to prioritize price-pressure over overnight gaps.** — Shifting weights toward price-pressure (Close/VWAP) exploits microstructure frictions that manifest during trading hours, which the empirical evidence suggests are more predictive than overnight gaps in this market.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a72fdc76` | 13 | evolved | -0.3350 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b0bd85d0.py
+++ child/a72fdc76.py
@@ -1,13 +1,43 @@
-"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+from helper import RANK, ZSCORE, TS_MEAN, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100+    # Extract panel components
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Microstructure: Price-Range normalized price pressure
+    # Using (H-L) to normalize for intraday volatility, preventing outlier dominance
+    range_vol = (h - l).replace(0, 1e-9)
+    price_pressure = ((c - vwap) / range_vol).clip(-5, 5)
+    
+    # 2. Volume-based anomaly: Abnormal volume pressure
+    # Focus on liquidity exhaustion events
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
+    liquidity_alpha = price_pressure * abnormal_vol
+    
+    # 3. Overnight component: Gap return
+    # Standard opening gap signal for early-day information diffusion
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    
+    # 4. Fusion: Combined signal with focus on price-pressure efficiency
+    # Higher weight on liquidity_alpha (price-pressure * vol) for higher RankIC
+    raw_alpha = 0.7 * ZSCORE(liquidity_alpha) + 0.3 * ZSCORE(gap)
+    
+    # 5. Market-Neutralization
+    # Filter beta to isolate idiosyncratic stock alpha component (residualization)
+    beta = REGBETA(raw_alpha, mkt_ret, 250)
+    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
+    
+    # 6. Smoothing: 30-bar EMA for responsive signal churn
+    # Faster window (30 vs 90) to increase information decay horizon match
+    smoothed_alpha = EMA(residual_alpha, 30)
+    
+    return RANK(smoothed_alpha)
```

