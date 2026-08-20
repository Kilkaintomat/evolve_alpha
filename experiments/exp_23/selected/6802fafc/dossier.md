# Фактор `6802fafc` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary data fields
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure Friction: Corwin-Schultz spread proxy (high/low ratio)
    # Provides a measure of liquidity friction/spread, which is less crowded than price-volume distance.
    # Using a 5-day rolling window to capture current microstructure shifts.
    h_l_ratio = (h / l).rolling(5).mean()
    spread = (h_l_ratio - 1) / 1.0
    
    # 2. Mean Reversion Signal: Deviation of price from volume-weighted typical price (TP)
    # TP captures the average price level, while volume weighting filters noise.
    tp = (h + l + c) / 3
    vw_tp = TS_MEAN(tp * v, 20) / (TS_MEAN(v, 20) + 1e-9)
    rev_signal = (tp - vw_tp) / (tp + 1e-9)
    
    # 3. Combine microstructure and mean reversion, normalizing for stability.
    # We utilize volatility (20-day) to scale the combined signal.
    vol = TS_STD(panel['ret'].unstack('secid'), 20) + 1e-9
    combined = (rev_signal - spread) / vol
    
    # 4. Persistence Control: Apply DECAYLINEAR to lower turnover.
    # 40-bar decay window balances information lag with cost reduction.
    smoothed = DECAYLINEAR(combined, 40)
    
    # 5. Final RANK to keep the signal stationary and cross-sectionally stable.
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3529 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4010 | она же до штрафа за оборот |
| `rank_ic` | +0.0290 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7827 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0080 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2893 | RankICIR на окне допуска |
| `sharpe_val` | +1.4881 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8376 | Calmar там же |
| `mdd_val` | +0.2697 | максимальная просадка там же |
| `b2_sharpe` | +3.4309 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6510 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1026 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.2366 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9949 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9912 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`9cc1c4dd`; explore=`8d1469c7`; inspirations=`adc74e75`, `8a2b5977`

## Why this mutation
This mutation introduces a microstructure-liquidity interaction mechanism to diversify from the price-volume reversal baseline. By incorporating the Corwin-Schultz spread proxy and using DECAYLINEAR for better turnover control, we address the harmful turnover and style crowding issues identified in the parent.

## Insights used
- [turnover_optimization][beneficial][medium]
- [mechanism_diversification][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced a Corwin-Schultz spread proxy to measure liquidity friction, capturing microstructure anomalies beyond simple mean-reversion.** — Liquidity friction often predicts near-term reversals better than simple price-volume distance, providing a more robust signal source that differentiates from pure momentum/reversal clones.
2. **Replaced simple TS_MEAN smoothing with DECAYLINEAR to improve persistence and reduce turnover.** — High turnover penalizes fitness significantly; DECAYLINEAR provides a more responsive yet smoother signal weighting, reducing unnecessary churn while maintaining information decay alignment.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6802fafc` | 6 | evolved | +2.3529 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9cc1c4dd` | 3 | evolved | +0.9587 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `71884152` | 1 | seed | +0.7609 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9cc1c4dd.py
+++ child/6802fafc.py
@@ -1,31 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, ZSCORE, RANK
-from seed_pools.ops import INDNEUTRALIZE
+from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculations
+    # Unstacking necessary data fields
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
-    sec = panel['sector'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
-    # 1. Volume-price divergence: VWAP relative to Close represents
-    # intraday microstructure pressure. Neutralized by sector to avoid style clusters.
-    div = INDNEUTRALIZE(vw / c - 1.0, sec)
+    # 1. Microstructure Friction: Corwin-Schultz spread proxy (high/low ratio)
+    # Provides a measure of liquidity friction/spread, which is less crowded than price-volume distance.
+    # Using a 5-day rolling window to capture current microstructure shifts.
+    h_l_ratio = (h / l).rolling(5).mean()
+    spread = (h_l_ratio - 1) / 1.0
     
-    # 2. Volatility scaling: Normalize the divergence signal by 20-day rolling
-    # volatility to avoid over-weighting volatile, low-conviction assets.
-    # Using ZSCORE on volatility-adjusted signal as a robust cross-sectional filter.
-    vol_adj = div / (TS_STD(c, 20) + 1e-9)
-    signal = ZSCORE(vol_adj)
+    # 2. Mean Reversion Signal: Deviation of price from volume-weighted typical price (TP)
+    # TP captures the average price level, while volume weighting filters noise.
+    tp = (h + l + c) / 3
+    vw_tp = TS_MEAN(tp * v, 20) / (TS_MEAN(v, 20) + 1e-9)
+    rev_signal = (tp - vw_tp) / (tp + 1e-9)
     
-    # 3. Macro regime conditioning: Use short-term USDRUB returns to
-    # tilt the ranking, capturing currency-linked cross-sectional patterns.
-    # The trend is captured as a 5-day return on the FX rate.
-    fx_trend = (fx / fx.shift(5)) - 1.0
+    # 3. Combine microstructure and mean reversion, normalizing for stability.
+    # We utilize volatility (20-day) to scale the combined signal.
+    vol = TS_STD(panel['ret'].unstack('secid'), 20) + 1e-9
+    combined = (rev_signal - spread) / vol
     
-    # Apply the macro tilt to the core microstructure signal.
-    # Ranking ensures the influence of the regime factor is cross-sectionally stable.
-    return signal * (1.0 + RANK(fx_trend))+    # 4. Persistence Control: Apply DECAYLINEAR to lower turnover.
+    # 40-bar decay window balances information lag with cost reduction.
+    smoothed = DECAYLINEAR(combined, 40)
+    
+    # 5. Final RANK to keep the signal stationary and cross-sectionally stable.
+    return RANK(smoothed)
```

