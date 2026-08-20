# Фактор `94dd670d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MAX, TS_MEAN, TS_SUM, SHIFT
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components as wide panels
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # 1. Structural Momentum: Use a longer window to capture persistent trends
    # (close - 20d max) captures deviation from local peak for structural momentum
    momentum = RANK(c - TS_MAX(c, 20))
    
    # 2. Intraday vs Overnight Decomposition
    # Gap (open vs prior close) vs Intraday (close vs open)
    gap = o - prev_c
    intraday = c - o
    gap_signal = RANK(gap - intraday)
    
    # 3. Liquidity & Volatility Normalization
    # Parkinson range as a robust vol proxy (high/low)
    vol = TS_MEAN(h / l - 1.0, 20)
    # Filter by 40-day mean value to ensure liquidity
    liq = INDNEUTRALIZE(TS_MEAN(v, 40), sec)
    
    # Combine: Scale momentum by gap behavior and divide by vol
    # Add liquidity factor as a secondary rank to favor deep-market names
    factor = (momentum + gap_signal) / (vol + 1e-6) + RANK(liq)
    
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7887 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1785 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2073 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2218 | RankICIR на окне допуска |
| `sharpe_val` | +0.6394 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9184 | Calmar там же |
| `mdd_val` | +0.2796 | максимальная просадка там же |
| `b2_sharpe` | +1.1188 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1590 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0927 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +155.8967 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5896 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`12ee5c23`; explore=`ccd713a0`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
I am combining the structural momentum logic of Parent 1 with the liquidity-filtering and gap-decomposition insights from the provided feedback to improve the signal's information decay and reduce turnover. By introducing a Parkinson-volatility scale and overnight gap analysis, the factor gains structural depth beyond simple price-based momentum.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Incorporated overnight/intraday decomposition by calculating the gap (open-prior_close) relative to the intraday move (close-open).** — Gap behavior is a structural alpha source on MOEX that avoids the high-noise intraday reversal patterns, improving the signal horizon.
2. **Introduced a volatility-scaling term using the Parkinson range (high/low) to normalize the influence of high-volatility names.** — Normalizing by range-based volatility prevents high-volatility names from dominating the cross-sectional rank, leading to more stable, higher-quality signals.
3. **Increased lookback windows for momentum components and applied a liquidity filter on daily turnover.** — Longer windows smooth out high-frequency noise, significantly reducing turnover and the associated regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `94dd670d` | 2 | evolved | +0.7887 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `12ee5c23` | 1 | seed | +0.5423 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/12ee5c23.py
+++ child/94dd670d.py
@@ -1,21 +1,36 @@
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
+from helper import RANK, TS_MAX, TS_MEAN, TS_SUM, SHIFT
 from seed_pools.ops import INDNEUTRALIZE
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    val = panel["value"].unstack("secid")
-    sec = panel["sector"].unstack("secid")
-    t1 = RANK(c - TS_MAX(c, 4))
-    t2 = TS_RANK(TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 40), sec), lo, 5), 3)
-    return (t1 ** t2) * -1.0+    # Extract necessary components as wide panels
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    sec = panel['sector'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    
+    # 1. Structural Momentum: Use a longer window to capture persistent trends
+    # (close - 20d max) captures deviation from local peak for structural momentum
+    momentum = RANK(c - TS_MAX(c, 20))
+    
+    # 2. Intraday vs Overnight Decomposition
+    # Gap (open vs prior close) vs Intraday (close vs open)
+    gap = o - prev_c
+    intraday = c - o
+    gap_signal = RANK(gap - intraday)
+    
+    # 3. Liquidity & Volatility Normalization
+    # Parkinson range as a robust vol proxy (high/low)
+    vol = TS_MEAN(h / l - 1.0, 20)
+    # Filter by 40-day mean value to ensure liquidity
+    liq = INDNEUTRALIZE(TS_MEAN(v, 40), sec)
+    
+    # Combine: Scale momentum by gap behavior and divide by vol
+    # Add liquidity factor as a secondary rank to favor deep-market names
+    factor = (momentum + gap_signal) / (vol + 1e-6) + RANK(liq)
+    
+    return RANK(factor)
```

