# Фактор `011484b2` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate 20-day price momentum (trend discovery)
    momentum = c - SHIFT(c, 20)
    
    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
    # This weights signal strength by relative execution pressure
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Combine momentum with volume convinction to ensure signal robustness
    # This filters out low-liquidity noise that drives spurious turnover
    signal = momentum * abnormal_vol
    
    # Return cross-sectional ZSCORE to normalize the factor distribution
    # This ensures the ranking is stable and respects cross-sectional constraints
    return ZSCORE(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3717 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5549 | она же до штрафа за оборот |
| `rank_ic` | +0.0153 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3165 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2026 | RankICIR на окне допуска |
| `sharpe_val` | +0.7892 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0355 | Calmar там же |
| `mdd_val` | +0.2992 | максимальная просадка там же |
| `b2_sharpe` | +2.5511 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3972 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0746 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.2750 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8834 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cffca043`; explore=`79e71138`; inspirations=`deddb5cc`, `73af7c4d`

## Why this mutation
I am combining the microstructure-aware liquidity conviction (volume weighting) with a robust, slower-moving trend signal to address the high turnover identified as harmful. By replacing the noisy intraday pressure with a 20-day trend signal scaled by relative volume volatility, I aim to smooth the ranking and improve the information decay horizon while maintaining the liquidity-conviction benefits.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][beneficial][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced instantaneous intraday price-range pressure with a 20-day volume-weighted momentum trend.** — The original intraday signal was too noisy and reactive, leading to excessive turnover; shifting to a 20-day horizon with volume weighting aligns the factor with liquidity conviction, improving sustainability.
2. **Introduced a volume-conviction weight (current volume / 60-day average volume) to scale the momentum signal.** — Weighting price changes by relative abnormal volume ensures that the signal only reacts to high-conviction moves, improving the signal-to-noise ratio compared to raw return-based momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cffca043.py
+++ child/011484b2.py
@@ -1,17 +1,24 @@
-"""Alpha#101 (Kakushadze 2016): ((close - open) / ((high - low) + .001)).
-
-Data: open, close, high, low.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-
+from helper import TS_MEAN, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    return (c - o) / ((h - lo) + 0.001)  # внутридневное давление close-open к диапазону+    # Unstacking data to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+    
+    # Calculate 20-day price momentum (trend discovery)
+    momentum = c - SHIFT(c, 20)
+    
+    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
+    # This weights signal strength by relative execution pressure
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
+    
+    # Combine momentum with volume convinction to ensure signal robustness
+    # This filters out low-liquidity noise that drives spurious turnover
+    signal = momentum * abnormal_vol
+    
+    # Return cross-sectional ZSCORE to normalize the factor distribution
+    # This ensures the ranking is stable and respects cross-sectional constraints
+    return ZSCORE(signal)
```

