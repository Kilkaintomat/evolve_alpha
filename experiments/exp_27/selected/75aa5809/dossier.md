# Фактор `75aa5809` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Component 1: 7-day mean-reversion, captures short-term price fluctuations
    # Using SCALE to maintain cross-sectional consistency
    rev = SCALE(TS_SUM(c, 7) / 7 - c)
    
    # Component 2: Microstructure pressure, VWAP vs Close deviation
    # Using ZSCORE to normalize the impact of price-volume divergence
    # Applying DECAYLINEAR for temporal stability (20-day window)
    vwap_dev = ZSCORE(DECAYLINEAR(c / vw - 1, 20))
    
    # Combined signal strategy: blend mean-reversion with microstructure pressure
    # Weighting tuned to favor signal persistence over erratic correlations
    return rev + 1.5 * vwap_dev
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1849 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0141 | она же до штрафа за оборот |
| `rank_ic` | +0.0044 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5982 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1667 | RankICIR на окне допуска |
| `sharpe_val` | +0.6129 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7462 | Calmar там же |
| `mdd_val` | +0.3659 | максимальная просадка там же |
| `b2_sharpe` | +0.8642 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1423 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0402 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.2983 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9273 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`01b29d01`; explore=`50419b31`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
I am replacing the high-churn 230-day correlation component with a lower-turnover, microstructure-informed VWAP-to-Close deviation metric to improve signal persistence and reduce the regularizer penalty. The new mechanism focuses on price-volume divergence, which addresses the harmful reliance on long-window correlation while keeping the signal aligned with recent price trends.

## Insights used
- [mechanism_design][harmful][high]: Current signal turnover (48.2) is high, incurring a 0.12 penalty. Reduce reliance on noise-heavy TS_CORR(230) and prioritize shorter, more robust windows or non-linear volume-price relations.
- [strategy_mutation][beneficial][high]: The short-term reversal (7-day) is mixed with a 230-day correlation. The long correlation window adds high turnover and slow adaptation. Replace the 230-window correlation with a faster microstructure-based flow metric.
- [new_mechanism][beneficial][high]: Introduce an overnight-gap component (open/close) or volume-weighted price deviation (vwap/close ratio). High turnover suggests price-volume interaction is more predictive than raw long-term correlations.

## Concrete changes from the parent
1. **Replaced the legacy 230-day autocorrelation term with a normalized VWAP-to-Close deviation metric, specifically using ZSCORE(close / vwap - 1) over a 20-day decay window.** — This change reduces signal noise by replacing an excessively long window with a focused, microstructure-consistent metric, which improves signal stability and reduces rank-turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `75aa5809` | 2 | evolved | -3.1849 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/01b29d01.py
+++ child/75aa5809.py
@@ -1,16 +1,21 @@
-"""Alpha#32 (Kakushadze 2016): (scale(((sum(close, 7) / 7) - close)) + (20 * scale(correlation(vwap, delay(close, 5), 230)))).
-
-Data: close, vwap.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SCALE, TS_SUM, SHIFT, TS_CORR
-
+from helper import SCALE, ZSCORE, TS_SUM, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
-    return SCALE(TS_SUM(c, 7) / 7 - c) + 20.0 * SCALE(TS_CORR(vw, SHIFT(c, 5), 230))  # реверсал к недельному среднему плюс долгая связь vwap с лагом close+    # Extract core price and volume data
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    
+    # Component 1: 7-day mean-reversion, captures short-term price fluctuations
+    # Using SCALE to maintain cross-sectional consistency
+    rev = SCALE(TS_SUM(c, 7) / 7 - c)
+    
+    # Component 2: Microstructure pressure, VWAP vs Close deviation
+    # Using ZSCORE to normalize the impact of price-volume divergence
+    # Applying DECAYLINEAR for temporal stability (20-day window)
+    vwap_dev = ZSCORE(DECAYLINEAR(c / vw - 1, 20))
+    
+    # Combined signal strategy: blend mean-reversion with microstructure pressure
+    # Weighting tuned to favor signal persistence over erratic correlations
+    return rev + 1.5 * vwap_dev
```

