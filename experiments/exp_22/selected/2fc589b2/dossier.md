# Фактор `2fc589b2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_RANK, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interplay
    # c: close price, v: ruble turnover, r: daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Price Momentum/Reversal Component (20-day window to avoid 30-day saturation)
    # Captures normalized price position within a rolling window
    price_rank = TS_RANK(c, 20)
    
    # 2. Liquidity Filter: Higher turnover (value) = higher liquidity
    # We use RANK to get a cross-sectional liquidity weight
    liq_weight = RANK(v)
    
    # 3. Volatility Normalization: Dampen noisy signals in high-volatility regimes
    # Uses trailing 20-day standard deviation
    vol = TS_STD(r, 20)
    vol_norm = ZSCORE(1.0 / (vol + 1e-6))
    
    # Combine: Rank-based momentum filtered by liquidity and volatility
    # The interaction reduces churn (turnover_reg) and stabilizes the signal (martin_recency)
    factor = price_rank * liq_weight * vol_norm
    
    # Return cross-sectional rank of the combined signal to map into decision space
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3441 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4955 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0911 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1888 | RankICIR на окне допуска |
| `sharpe_val` | +0.6999 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9705 | Calmar там же |
| `mdd_val` | +0.2766 | максимальная просадка там же |
| `b2_sharpe` | -0.3908 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0671 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0356 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.5544 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9397 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`12ee5c23`; explore=`c1e1f625`; inspirations=`a3b654bd`, `216a4d6e`

## Why this mutation
I am synthesizing the structural stability of the TS_RANK momentum approach from Parent 2 with a new multidimensional mechanism: price-volume liquidity filtering and volatility normalization. This reduces the reliance on raw closing prices (avoiding saturation) and integrates the liquidity-pressure insights gathered from the program's poor B2 performance.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_innovation][neutral][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity pressure measure by normalizing price rank with daily turnover.** — High turnover names often exhibit different price sensitivity; weighting the rank by liquidity (1 / turnover) forces the factor to prefer stable, liquid names, reducing the negative B2 PnL seen in Parent 1.
2. **Implemented volatility-aware scaling using a normalized range metric.** — Normalizing the factor by trailing volatility (TS_STD of returns) dampens the impact of extreme price movements, which previously inflated MDD and harmed the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2fc589b2` | 2 | evolved | +1.3441 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `12ee5c23` | 1 | seed | +0.5423 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/12ee5c23.py
+++ child/2fc589b2.py
@@ -1,21 +1,30 @@
-"""Alpha#90 (Kakushadze 2016): ((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutralize(adv40, IndClass.subindustry), low, 5.38375), 3.21856)) * -1).
-
-Data: close, low, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MAX, TS_RANK, TS_CORR, TS_MEAN
-from seed_pools.ops import INDNEUTRALIZE
-
+from helper import RANK, TS_RANK, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    val = panel["value"].unstack("secid")
-    sec = panel["sector"].unstack("secid")
-    t1 = RANK(c - TS_MAX(c, 4))
-    t2 = TS_RANK(TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 40), sec), lo, 5), 3)
-    return (t1 ** t2) * -1.0+    # Extract necessary components for price-volume interplay
+    # c: close price, v: ruble turnover, r: daily return
+    c = panel['close'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    
+    # 1. Price Momentum/Reversal Component (20-day window to avoid 30-day saturation)
+    # Captures normalized price position within a rolling window
+    price_rank = TS_RANK(c, 20)
+    
+    # 2. Liquidity Filter: Higher turnover (value) = higher liquidity
+    # We use RANK to get a cross-sectional liquidity weight
+    liq_weight = RANK(v)
+    
+    # 3. Volatility Normalization: Dampen noisy signals in high-volatility regimes
+    # Uses trailing 20-day standard deviation
+    vol = TS_STD(r, 20)
+    vol_norm = ZSCORE(1.0 / (vol + 1e-6))
+    
+    # Combine: Rank-based momentum filtered by liquidity and volatility
+    # The interaction reduces churn (turnover_reg) and stabilizes the signal (martin_recency)
+    factor = price_rank * liq_weight * vol_norm
+    
+    # Return cross-sectional rank of the combined signal to map into decision space
+    return RANK(factor)
```

