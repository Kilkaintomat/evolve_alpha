# Фактор `7c7b3b83` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume components for microstructure signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['adj_close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate intraday performance and overnight gap
    # Intraday momentum captures reaction to daily news
    intraday = (c / o) - 1
    overnight = (o / prev_c) - 1
    
    # Price-VWAP pressure measures trading intensity bias
    pressure = (c / vwap) - 1
    
    # Extract USDRUB trend to condition the signal (macro regime filtering)
    rub_trend = TS_MEAN(usdrub.pct_change(10), 20)
    
    # Build the base signal by aggregating components and conditioning on macro trend
    # The interaction between price pressure and macro trend filters noise
    combined = (intraday + overnight + pressure) * (1 + rub_trend)
    
    # Use 40-bar EMA to smooth the signal and reduce turnover
    # This increases the information horizon and improves survival of costs
    smoothed = EMA(combined, 40)
    
    # Return ZSCORE to maintain cross-sectional consistency for book projection
    # This forces the signal to have zero mean and unit variance per bar
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0530 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0376 | она же до штрафа за оборот |
| `rank_ic` | -0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.9407 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2011 | RankICIR на окне допуска |
| `sharpe_val` | -0.0480 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1589 | Calmar там же |
| `mdd_val` | +0.5527 | максимальная просадка там же |
| `b2_sharpe` | -0.3177 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0574 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0373 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.1609 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9da0a560`; explore=`2f981698`; inspirations=`6ce2197e`, `def4d358`

## Why this mutation
This factor departs from simple momentum by combining microstructure-based price-volume pressure with exogenous macro conditioning (USDRUB return trends). By integrating an overnight-intraday gap signal and normalizing with ZSCORE, we address the turnover and signal-decay issues identified in the parent programs.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [information_horizon][harmful][high]

## Concrete changes from the parent
1. **Implemented a multi-component alpha signal by combining intraday return, overnight gap, and price-to-VWAP pressure.** — This exploits microstructure friction to capture price discovery processes, which provides more structural persistence than raw price momentum.
2. **Added exogenous macro-conditioning via USDRUB trend interaction.** — Conditioning the factor on the prevailing FX regime helps the model adapt to different market volatility phases, reducing the dispersion penalty.
3. **Introduced ZSCORE normalization and EMA smoothing.** — Normalization stabilizes the cross-sectional distribution, while smoothing increases the information horizon, curbing the high turnover observed in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7c7b3b83` | 2 | evolved | -3.0530 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9da0a560` | 1 | seed | -2.5384 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9da0a560.py
+++ child/7c7b3b83.py
@@ -1,22 +1,35 @@
-"""Alpha#78 (Kakushadze 2016): (rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19.7428), sum(adv40, 19.7428), 6.83313))^rank(correlation(rank(vwap), rank(volume), 5.77492))).
-
-Data: low, volume, vwap, value (adv40).
-Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_SUM, TS_CORR
-
+from helper import ZSCORE, EMA, TS_MEAN, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
-    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
-    adv40 = TS_MEAN(val, 40)
-    mix = lo * 0.352233 + vw * (1 - 0.352233)
-    base = RANK(TS_CORR(TS_SUM(mix, 19), TS_SUM(adv40, 19), 6))
-    expo = RANK(TS_CORR(RANK(vw), RANK(v), 5))
-    return base ** expo  # степенная комбинация корреляций смеси low/vwap и vwap/volume+    # Extract prices and volume components for microstructure signals
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = panel['adj_close'].unstack('secid').shift(1)
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # Calculate intraday performance and overnight gap
+    # Intraday momentum captures reaction to daily news
+    intraday = (c / o) - 1
+    overnight = (o / prev_c) - 1
+    
+    # Price-VWAP pressure measures trading intensity bias
+    pressure = (c / vwap) - 1
+    
+    # Extract USDRUB trend to condition the signal (macro regime filtering)
+    rub_trend = TS_MEAN(usdrub.pct_change(10), 20)
+    
+    # Build the base signal by aggregating components and conditioning on macro trend
+    # The interaction between price pressure and macro trend filters noise
+    combined = (intraday + overnight + pressure) * (1 + rub_trend)
+    
+    # Use 40-bar EMA to smooth the signal and reduce turnover
+    # This increases the information horizon and improves survival of costs
+    smoothed = EMA(combined, 40)
+    
+    # Return ZSCORE to maintain cross-sectional consistency for book projection
+    # This forces the signal to have zero mean and unit variance per bar
+    return ZSCORE(smoothed)
```

