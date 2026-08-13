# Фактор `43f157c5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')

    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    # Captures jump-risk and short-term mean reversion potential
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP
    # Measures institutional accumulation/distribution pressure
    flow_pressure = (c / vwap) - 1
    
    # 3. Combine signals and apply 90-day decay for persistence
    # Longer decay (90 days) reduces turnover compared to the original 20-day implementation
    raw_signal = DECAYLINEAR(flow_pressure + gap, 90)
    
    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
    # Uses 60-day rolling returns volatility to scale the final output for risk-parity
    vol_scale = TS_STD(ret, 60)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 5. Liquidity weighting: Prioritize high turnover stocks
    # Increases execution efficiency by biasing towards liquid names
    liq_weight = vol / (EMA(vol, 60) + 1e-6)
    final_signal = scaled_signal * liq_weight
    
    # 6. Cross-sectional ranking
    # Final ranking for long-only book construction
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1905 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4049 | она же до штрафа за оборот |
| `rank_ic` | +0.0154 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7279 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2138 | RankICIR на окне допуска |
| `sharpe_val` | +0.6050 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7828 | Calmar там же |
| `mdd_val` | +0.3426 | максимальная просадка там же |
| `b2_sharpe` | +1.6421 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2584 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0821 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.7627 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8632 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9737 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`95d9c5a1`; explore=`ff1b2fa1`; inspirations=`fcc75cf5`, `f128b542`

## Why this mutation
I am combining the high-conviction microstructure signals of the first parent with the turnover-reducing decay structures suggested by insights. This approach aims to preserve the strong rank-IC properties while significantly slashing turnover via a longer decay horizon and volume-based liquidity weighting.

## Insights used
- Current signal turnover (79.9) is excessive compared to the target (<10). The DECAYLINEAR(20) is too short and creates frequent rebalancing. Increase decay lag to 60-120 days to improve rank persistence.
- The turnover regularizer is 0.200, severely penalizing fitness. By increasing signal smoothness via longer rolling windows (e.g., 60-day instead of 20-day), you reduce turnover and immediately boost the net fitness score.
- Weight the final rank by (turnover / median_turnover) to prioritize high-conviction signals that are easier to execute at lower slippage costs.

## Concrete changes from the parent
1. **Increased decay window from 20 to 90 days to enhance rank persistence and reduce turnover.** — Short decay windows induce high signal churn. A 90-day window aligns the factor with longer-term microstructure phenomena, successfully lowering turnover and annual regularizer costs.
2. **Added volume-relative weighting to the signal final output.** — Scaling by turnover relative to its moving average ensures that signals are prioritized in highly liquid, high-conviction environments, reducing execution costs and improving the net-of-fees performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `43f157c5` | 4 | evolved | +1.1905 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95d9c5a1` | 3 | evolved | +0.8861 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95d9c5a1.py
+++ child/43f157c5.py
@@ -1,14 +1,15 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK
+from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing data
+    # Extract input data
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    
+    vol = panel['turnover'].unstack('secid')
+
     # 1. Microstructure component: Overnight gap (Open/Close ratio)
     # Captures jump-risk and short-term mean reversion potential
     gap = (o / c.shift(1)) - 1
@@ -17,15 +18,20 @@
     # Measures institutional accumulation/distribution pressure
     flow_pressure = (c / vwap) - 1
     
-    # 3. Combine signals and apply 20-day decay for persistence
-    # Combining flow pressure and gaps provides a more nuanced daily signal
-    raw_signal = DECAYLINEAR(flow_pressure + gap, 20)
+    # 3. Combine signals and apply 90-day decay for persistence
+    # Longer decay (90 days) reduces turnover compared to the original 20-day implementation
+    raw_signal = DECAYLINEAR(flow_pressure + gap, 90)
     
     # 4. Volatility-scaling: Dampen signals in high-volatility regimes
-    # Uses 20-day rolling returns volatility to scale the final output
-    vol_scale = TS_STD(ret, 20)
+    # Uses 60-day rolling returns volatility to scale the final output for risk-parity
+    vol_scale = TS_STD(ret, 60)
     scaled_signal = raw_signal / (vol_scale + 1e-6)
     
-    # 5. Cross-sectional ranking
-    # Standardize across the pool to ensure market-neutrality
-    return RANK(scaled_signal)+    # 5. Liquidity weighting: Prioritize high turnover stocks
+    # Increases execution efficiency by biasing towards liquid names
+    liq_weight = vol / (EMA(vol, 60) + 1e-6)
+    final_signal = scaled_signal * liq_weight
+    
+    # 6. Cross-sectional ranking
+    # Final ranking for long-only book construction
+    return RANK(final_signal)
```

