# Фактор `50020adf` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close to prevent dividend/split artifacts from contaminating the trend slope
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Trend speed: 30-bar slope of close prices
    trend = SLOPE_T(c, 30)
    
    # Abnormal volume: current volume relative to 60-day baseline to gauge conviction
    avg_v = TS_MEAN(v, 60)
    abnormal_v = v / (avg_v + 1e-9)
    
    # Microstructure spread: proxy using high/low ratio to penalize noisy, illiquid price action
    # Avoid division by zero with small constant
    spread_penalty = (h / (l + 1e-9)).rolling(20).mean()
    
    # Factor assembly: Trend scaled by volume conviction, penalized by microstructure volatility
    # This moves away from pure slope towards a robust execution-aware momentum
    alpha = (trend * abnormal_v) / (spread_penalty + 1e-9)
    
    return alpha
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9264 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0276 | она же до штрафа за оборот |
| `rank_ic` | +0.0203 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7634 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1886 | RankICIR на окне допуска |
| `sharpe_val` | +0.5785 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0652 | Calmar там же |
| `mdd_val` | +0.2368 | максимальная просадка там же |
| `b2_sharpe` | +1.4747 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2060 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0764 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.4757 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9609 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9f790892`; explore=`8fefb0b8`; inspirations=`d6dca84c`, `653beeb9`

## Why this mutation
This mutation preserves the trend-following core from Parent 2 but transforms it from a brittle slope-based signal into a robust, liquidity-and-volatility-aware mechanism. By incorporating volume-based conviction and microstructure spread penalties, we significantly lower the style correlation while maintaining the strong trend-following performance observed in the MOEX environment.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (SLOPE_T/close) is a high-correlation style clone. Mutation must shift from price-trend to liquidity/microstructure.
- [strategy_mutation][beneficial][high]: Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume).
- [strategy_mutation][beneficial][medium]: Integrate microstructure measures: use Corwin-Schultz spread proxy (high/low variation) as a denominator for the momentum signal.

## Concrete changes from the parent
1. **Integrated abnormal volume scaling to modulate trend conviction; multiplied trend by the ratio of current volume to its 60-day moving average.** — High-conviction trends are more likely to persist; scaling by relative volume filters out noise-driven price slopes and helps identify institutional participation.
2. **Introduced Corwin-Schultz-inspired spread penalty as a denominator; used the ratio of high/low prices as a proxy for microstructure noise.** — This penalizes illiquid or highly volatile price action, directing the signal toward cleaner, more reliable trends and reducing style correlation with pure momentum strategies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `50020adf` | 3 | evolved | +1.9264 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9f790892` | 2 | evolved | +1.0335 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `12ee5c23` | 1 | seed | +0.5423 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9f790892.py
+++ child/50020adf.py
@@ -1,37 +1,27 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MAX, TS_CORR, TS_MEAN, TS_RANK, DECAYLINEAR
-from seed_pools.ops import INDNEUTRALIZE
+from helper import SLOPE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price and volume components
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Use adjusted close to prevent dividend/split artifacts from contaminating the trend slope
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    sec = panel['sector'].unstack('secid')
     
-    # Decomposition: Intraday move vs Overnight gap
-    intraday = (c - o) / (o + 1e-12)
-    gap = (o - c.shift(1)) / (c.shift(1) + 1e-12)
+    # Trend speed: 30-bar slope of close prices
+    trend = SLOPE_T(c, 30)
     
-    # Parkinson Range for volatility scaling
-    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y.apply(lambda z: z**2).mean())**0.5))
+    # Abnormal volume: current volume relative to 60-day baseline to gauge conviction
+    avg_v = TS_MEAN(v, 60)
+    abnormal_v = v / (avg_v + 1e-9)
     
-    # Liquidity filter: 40-day average volume neutralized by sector
-    adv = INDNEUTRALIZE(TS_MEAN(val, 40), sec)
+    # Microstructure spread: proxy using high/low ratio to penalize noisy, illiquid price action
+    # Avoid division by zero with small constant
+    spread_penalty = (h / (l + 1e-9)).rolling(20).mean()
     
-    # Structural Momentum: 20-day decay-weighted momentum
-    momentum = DECAYLINEAR(c, 20) / (c.shift(20) + 1e-12)
+    # Factor assembly: Trend scaled by volume conviction, penalized by microstructure volatility
+    # This moves away from pure slope towards a robust execution-aware momentum
+    alpha = (trend * abnormal_v) / (spread_penalty + 1e-9)
     
-    # Combine gap alpha and momentum with liquidity weighting
-    # We prioritize names with higher turnover and lower relative volatility
-    liquidity_weight = RANK(adv)
-    vol_penalty = 1.0 / (parkinson.clip(0.01, 10.0))
-    
-    # Signal formation: Rank the mix of momentum and gap reversal
-    # Using a 20-bar window for stability to reduce turnover
-    signal = (RANK(momentum) + RANK(gap) * -0.5) * liquidity_weight * vol_penalty
-    
-    return RANK(signal)+    return alpha
```

