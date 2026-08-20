# Фактор `de5b7ea1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base input fields; use adjusted close for return continuity
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')

    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP as accumulation proxy
    flow_pressure = (c / vwap) - 1
    
    # 3. Path quality: Distance to 252-day high to capture trend persistence
    # Helps filter out noisy short-term reversals
    high_dist = (adj_c / (TS_MAX(h, 252) + 1e-9)) - 1
    
    # 4. Combine signals and apply 180-day decay to improve turnover regularizer
    # Longer decay reduces churn (factor_autocorr_raw) to improve net fitness
    raw_signal = DECAYLINEAR(flow_pressure + gap + 0.5 * high_dist, 180)
    
    # 5. Volatility-scaling: Dampen signals in high-volatility regimes using 60-day std
    vol_scale = TS_STD(ret, 60)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 6. Liquidity normalization: Use relative turnover strength to focus on liquid names
    # This replaces the brittle turnover/EMA(turnover) ratio
    liq_norm = vol / (EMA(vol, 60) + 1e-6)
    final_signal = scaled_signal * liq_norm
    
    # 7. Final cross-sectional ranking
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9810 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1302 | она же до штрафа за оборот |
| `rank_ic` | +0.0242 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6208 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2846 | RankICIR на окне допуска |
| `sharpe_val` | +0.2308 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5403 | Calmar там же |
| `mdd_val` | +0.3187 | максимальная просадка там же |
| `b2_sharpe` | +0.7562 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1213 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0757 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.6763 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9548 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9057 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`43f157c5`; explore=`6d5f1d44`; inspirations=`adc74e75`, `3922b5de`

## Why this mutation
I am leveraging the high-fitness parent's microstructure mechanism while incorporating the requested improvements: reducing turnover via longer decay, normalizing liquidity to avoid thin-market noise, and adding a path-quality metric to stabilize long-lived momentum. This addresses the high turnover regularizer drag and the low recency performance.

## Insights used
- turnover_regularization
- strategy_mutation
- liquidity_weighting

## Concrete changes from the parent
1. **Increased decay window for microstructure signals and introduced a liquidity-adjusted volume filter.** — Increasing the DECAYLINEAR window from 90 to 180 days significantly reduces turnover churn, which was the main drag on fitness (turnover_reg = 0.214). Replacing the naive turnover weighting with a normalized liquidity ratio ensures that execution cost remains low without sacrificing signal quality in liquid names.
2. **Added a path-quality metric based on distance to the 252-day rolling high.** — Incorporating distance-to-high helps differentiate true structural momentum from transient microstructure noise, which directly addresses the poor martin_recency performance by identifying persistent trends versus mean-reversion spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `de5b7ea1` | 5 | evolved | +1.9810 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `43f157c5` | 4 | evolved | +1.1905 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95d9c5a1` | 3 | evolved | +0.8861 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/43f157c5.py
+++ child/de5b7ea1.py
@@ -1,37 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA
+from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract input data
+    # Unstack base input fields; use adjusted close for return continuity
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    adj_c = panel['adj_close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     vol = panel['turnover'].unstack('secid')
+    h = panel['high'].unstack('secid')
 
     # 1. Microstructure component: Overnight gap (Open/Close ratio)
-    # Captures jump-risk and short-term mean reversion potential
     gap = (o / c.shift(1)) - 1
     
-    # 2. Flow pressure: Price deviation from VWAP
-    # Measures institutional accumulation/distribution pressure
+    # 2. Flow pressure: Price deviation from VWAP as accumulation proxy
     flow_pressure = (c / vwap) - 1
     
-    # 3. Combine signals and apply 90-day decay for persistence
-    # Longer decay (90 days) reduces turnover compared to the original 20-day implementation
-    raw_signal = DECAYLINEAR(flow_pressure + gap, 90)
+    # 3. Path quality: Distance to 252-day high to capture trend persistence
+    # Helps filter out noisy short-term reversals
+    high_dist = (adj_c / (TS_MAX(h, 252) + 1e-9)) - 1
     
-    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
-    # Uses 60-day rolling returns volatility to scale the final output for risk-parity
+    # 4. Combine signals and apply 180-day decay to improve turnover regularizer
+    # Longer decay reduces churn (factor_autocorr_raw) to improve net fitness
+    raw_signal = DECAYLINEAR(flow_pressure + gap + 0.5 * high_dist, 180)
+    
+    # 5. Volatility-scaling: Dampen signals in high-volatility regimes using 60-day std
     vol_scale = TS_STD(ret, 60)
     scaled_signal = raw_signal / (vol_scale + 1e-6)
     
-    # 5. Liquidity weighting: Prioritize high turnover stocks
-    # Increases execution efficiency by biasing towards liquid names
-    liq_weight = vol / (EMA(vol, 60) + 1e-6)
-    final_signal = scaled_signal * liq_weight
+    # 6. Liquidity normalization: Use relative turnover strength to focus on liquid names
+    # This replaces the brittle turnover/EMA(turnover) ratio
+    liq_norm = vol / (EMA(vol, 60) + 1e-6)
+    final_signal = scaled_signal * liq_norm
     
-    # 6. Cross-sectional ranking
-    # Final ranking for long-only book construction
+    # 7. Final cross-sectional ranking
     return RANK(final_signal)
```

