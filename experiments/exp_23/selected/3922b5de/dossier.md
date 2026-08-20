# Фактор `3922b5de` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary data fields from the panel
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate 20-day price momentum
    momentum = c - SHIFT(c, 20)
    # Normalize by average volume to account for liquidity differences
    avg_vol = TS_MEAN(v, 20)
    # Compute price movement relative to volume, penalizing low-volume price spikes
    vol_adj_momentum = momentum / (avg_vol + 1e-9)
    # Scale by trailing volatility to dampen signals in high-volatility regimes
    # Using 20-day window for consistency with momentum horizon
    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
    factor = vol_adj_momentum / (volatility + 1e-9)
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5622 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7251 | она же до штрафа за оборот |
| `rank_ic` | +0.0191 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7677 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2294 | RankICIR на окне допуска |
| `sharpe_val` | +0.8301 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1360 | Calmar там же |
| `mdd_val` | +0.2734 | максимальная просадка там же |
| `b2_sharpe` | +1.8893 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2674 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0790 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.1405 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8645 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d1e10707`; explore=`7d7e9a87`; inspirations=`e0684924`, `95bd2e96`

## Why this mutation
I am replacing a redundant price-momentum signal with a liquidity-aware volume-price interaction mechanism. By conditioning price trends on relative trading volume and adjusting for volatility, the factor reduces style correlation and improves signal responsiveness to microstructure flow.

## Insights used
- strategy_mutation
- mechanism_reinitialization

## Concrete changes from the parent
1. **Implemented a volume-sensitive price momentum signal using the ratio of price change to trading volume.** — Standard momentum is redundant in the current library. Dividing price returns by volume acts as a proxy for 'liquidity-adjusted' price movement, rewarding trends that occur with significant trading activity and filtering out low-volume noise.
2. **Incorporated volatility-scaling using a trailing standard deviation of daily returns.** — Scaling by volatility (TS_STD) dampens signals in high-volatility regimes where price movements are less structural, reducing drawdown risk and improving the risk-adjusted return (Sharpe).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3922b5de` | 2 | evolved | +1.5622 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d1e10707.py
+++ child/3922b5de.py
@@ -1,11 +1,19 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+from helper import SHIFT, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract necessary data fields from the panel
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    # Calculate 20-day price momentum
+    momentum = c - SHIFT(c, 20)
+    # Normalize by average volume to account for liquidity differences
+    avg_vol = TS_MEAN(v, 20)
+    # Compute price movement relative to volume, penalizing low-volume price spikes
+    vol_adj_momentum = momentum / (avg_vol + 1e-9)
+    # Scale by trailing volatility to dampen signals in high-volatility regimes
+    # Using 20-day window for consistency with momentum horizon
+    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
+    factor = vol_adj_momentum / (volatility + 1e-9)
+    return factor
```

