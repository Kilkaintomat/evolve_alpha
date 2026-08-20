# Фактор `74666fa0` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SHIFT, SLOPE_T, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and trend analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. VWAP Mean Reversion: Captures intraday price-value divergence
    # Pressure is negative when price is above VWAP, signaling potential reversion
    vwap_pressure = -(c - vwap) / (c + 1e-9)

    # 2. Trend-Aware Overnight Sentiment: Captures gap drift from the previous close
    # Multiplied by 5d slope to ensure alignment with recent price momentum
    trend_gate = np.sign(SLOPE_T(c, 5))
    gap = ((o / (c_lag + 1e-9)) - 1.0) * trend_gate

    # 3. Dynamic Liquidity and Volatility Scaling
    # Parkinson range for volatility, 20d rank for relative turnover
    log_range = np.log(h / (l + 1e-9))
    vol_norm = log_range.rolling(10).mean() + 1e-9
    # Use 20d rank turnover to handle lumpy liquidity regimes adaptively
    turnover_rank = TS_RANK(val, 20)
    
    # 4. Composite Alpha Generation
    # Interaction between microstructure pressure and trend-filtered gap
    # Damped by short-term vol and scaled by relative turnover rank
    raw_signal = (vwap_pressure + gap) / (vol_norm + 1e-9) * turnover_rank
    
    # 5. Signal Persistence and Ranking
    # Reduced EMA to 10 days to better match the 1.1d decay horizon
    # This balances immediate reactivity with necessary noise reduction
    smoothed = EMA(raw_signal, 10)
    
    # RANK ensures cross-sectional stability for beta-neutral projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5101 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2572 | она же до штрафа за оборот |
| `rank_ic` | +0.0013 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.4270 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1452 | RankICIR на окне допуска |
| `sharpe_val` | -0.4345 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0260 | Calmar там же |
| `mdd_val` | +0.4586 | максимальная просадка там же |
| `b2_sharpe` | -2.0375 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2266 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0205 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.1538 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8221 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`1d23ce1c`; inspirations=`4f08f7e3`, `99f1e5af`

## Why this mutation
The current signal suffers from excessive lag and turnover due to the 60d EMA. I am introducing a dual-stream approach: a fast microstructure component for immediate alpha capture and a slower trend-filter component, rebalanced with shorter lookback windows to correct the identified decay-horizon mismatch.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.957) and high turnover (32.7). The EMA(60) induces excessive lag.
- [strategy_mutation][beneficial][high]: Add an interaction term: multiply the gap signal by the sign of the recent 5-day trend (using SLOPE_T).
- [matrix_reinitialization][beneficial][medium]: The vol_scale component uses a 60-day median turnover. Replace this with a 20-day rank of turnover relative to its own history.

## Concrete changes from the parent
1. **Reduced smoothing and parameter lookbacks to improve information decay; specifically reduced EMA window from 60 to 10 days.** — High autocorrelation and low information decay suggest the signals are being over-smoothed. Faster adaptation is needed to capture the alpha identified in short-term microstructure.
2. **Introduced a trend-aware interaction gate for the overnight gap signal using a 5-day directional slope.** — Multiplying the gap signal by the trend sign ensures the signal aligns with the prevailing momentum, reducing the incidence of 'catching falling knives' and improving the robustness of the overnight drift signal.
3. **Replaced static median liquidity scaling with a rolling 20-day rank of turnover.** — MOEX liquidity is notoriously lumpy. Using a relative rank normalization over a shorter window makes the signal more adaptive to recent market participation levels rather than long-term averages.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74666fa0` | 16 | evolved | -0.5101 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28430cd5.py
+++ child/74666fa0.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_CORR, TS_MEAN
+from helper import EMA, RANK, SHIFT, SLOPE_T, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price/volume primitives
+    # Unpack primitives for microstructure and trend analysis
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
+    c_lag = SHIFT(c, 1)
 
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Measures transient liquidity shocks using high/low price ratios
-    ratio = (np.log(h / l))**2
-    beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
-    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
+    # 1. VWAP Mean Reversion: Captures intraday price-value divergence
+    # Pressure is negative when price is above VWAP, signaling potential reversion
+    vwap_pressure = -(c - vwap) / (c + 1e-9)
 
-    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
-    # Adding this complements intraday spread data
-    gap = (o / c.shift(1)) - 1.0
+    # 2. Trend-Aware Overnight Sentiment: Captures gap drift from the previous close
+    # Multiplied by 5d slope to ensure alignment with recent price momentum
+    trend_gate = np.sign(SLOPE_T(c, 5))
+    gap = ((o / (c_lag + 1e-9)) - 1.0) * trend_gate
 
-    # 3. Relationship Strength: Short-window correlation (15d) for transient anomalies
-    # Captures volume-price conviction in the liquidity regime
-    mid = (h + l) / 2
-    adv20 = TS_MEAN(val, 20)
-    conviction = TS_CORR(mid, adv20, 15)
-
-    # 4. Alpha Synthesis: Combine friction with overnight gaps and conviction
-    # Friction (spread) acts as the anomaly magnitude, gap/conviction as filters
-    raw_signal = (conviction * spread) + gap
-
-    # 5. Smoothing: Faster 15d EMA reduces lag and improves RankIC
-    # Balanced to preserve signal without excessive turnover
-    smoothed = EMA(raw_signal, 15)
-
-    # Final cross-sectional rank for stable beta-neutral book positioning
+    # 3. Dynamic Liquidity and Volatility Scaling
+    # Parkinson range for volatility, 20d rank for relative turnover
+    log_range = np.log(h / (l + 1e-9))
+    vol_norm = log_range.rolling(10).mean() + 1e-9
+    # Use 20d rank turnover to handle lumpy liquidity regimes adaptively
+    turnover_rank = TS_RANK(val, 20)
+    
+    # 4. Composite Alpha Generation
+    # Interaction between microstructure pressure and trend-filtered gap
+    # Damped by short-term vol and scaled by relative turnover rank
+    raw_signal = (vwap_pressure + gap) / (vol_norm + 1e-9) * turnover_rank
+    
+    # 5. Signal Persistence and Ranking
+    # Reduced EMA to 10 days to better match the 1.1d decay horizon
+    # This balances immediate reactivity with necessary noise reduction
+    smoothed = EMA(raw_signal, 10)
+    
+    # RANK ensures cross-sectional stability for beta-neutral projection
     return RANK(smoothed)
```

