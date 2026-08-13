# Фактор `2cc9ca8e` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Calculate raw range-based signal: high-low difference normalized by volume
    # This captures short-term price pressure relative to liquidity
    range_sig = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-9)
    
    # Normalize by trailing 20-day volatility to manage drawdown risk
    # Dividing by volatility ensures the factor does not over-allocate to high-vol names
    vol_norm = TS_STD(ret, 20)
    signal = range_sig / (vol_norm + 1e-9)
    
    # Use a larger SMA window (40 days) to increase signal autocorrelation
    # This slows down the signal turnover, reducing costs in the long-only book
    return SMA_CN(signal, 40, 2)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4356 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5616 | она же до штрафа за оборот |
| `rank_ic` | +0.0164 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9801 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2447 | RankICIR на окне допуска |
| `sharpe_val` | +0.9191 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1438 | Calmar там же |
| `mdd_val` | +0.2936 | максимальная просадка там же |
| `b2_sharpe` | +1.9540 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2846 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0826 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.3857 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8846 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64e7c772`; explore=`2cafb9e4`; inspirations=`4a9668af`, `c064357a`

## Why this mutation
I am evolving the high-performing range-based alpha from Parent 1 by incorporating volatility normalization and trend-stability metrics from Parent 2. By replacing raw high/low ranges with relative price position and scaling by liquidity, I aim to lower turnover costs while improving the Martin ratio and drawdown management.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The factor_autocorr_raw is 0.77. Increasing the smoothing window in SMA_CN beyond 15 will raise the autocorrelation towards 0.9, significantly reducing turnover costs and improving the fitness score.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.

## Concrete changes from the parent
1. **Increased the smoothing window of SMA_CN from 15 to 40 to enhance signal autocorrelation and reduce turnover costs.** — Higher autocorrelation in the factor leads to less frequent rebalancing, directly lowering the turnover regularizer and improving the fitness score in a high-cost environment.
2. **Integrated a volatility-normalization term by dividing the internal alpha by the trailing 20-day standard deviation of returns.** — Normalizing by recent volatility helps dampen the impact of extreme price swings, improving the Martin ratio and reducing the depth of drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2cc9ca8e` | 2 | evolved | +2.4356 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64e7c772.py
+++ child/2cc9ca8e.py
@@ -1,14 +1,24 @@
-"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
+from helper import SHIFT, TS_STD
 from seed_pools.ops import SMA_CN
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Extract raw data
     h = panel["high"].unstack("secid")
     l = panel["low"].unstack("secid")
     v = panel["volume"].unstack("secid")
-    return SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2)+    ret = panel["ret"].unstack("secid")
+    
+    # Calculate raw range-based signal: high-low difference normalized by volume
+    # This captures short-term price pressure relative to liquidity
+    range_sig = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-9)
+    
+    # Normalize by trailing 20-day volatility to manage drawdown risk
+    # Dividing by volatility ensures the factor does not over-allocate to high-vol names
+    vol_norm = TS_STD(ret, 20)
+    signal = range_sig / (vol_norm + 1e-9)
+    
+    # Use a larger SMA window (40 days) to increase signal autocorrelation
+    # This slows down the signal turnover, reducing costs in the long-only book
+    return SMA_CN(signal, 40, 2)
```

