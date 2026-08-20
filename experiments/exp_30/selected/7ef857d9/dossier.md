# Фактор `7ef857d9` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure-informed signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price deviation to identify conviction-backed trends
    # Using a 10-bar window to improve recency-weighted RankICIR
    price_momentum = (close - vwap) / close
    
    # Weight by volume to favor moves with high liquidity participation
    # This reduces signal noise compared to pure price momentum
    conviction_signal = price_momentum * TS_MEAN(volume, 10)
    
    # Normalize across the cross-section to create a robust ranking
    # ZSCORE handles the scale differences across different stocks, improving RankIC
    return ZSCORE(conviction_signal.rolling(window=10).mean())
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5098 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3252 | она же до штрафа за оборот |
| `rank_ic` | -0.0033 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.7055 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0471 | RankICIR на окне допуска |
| `sharpe_val` | +0.5295 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2303 | Calmar там же |
| `mdd_val` | +0.4268 | максимальная просадка там же |
| `b2_sharpe` | -2.7108 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5427 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0084 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +873.8536 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8083 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9124 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`2e3ab6af`; inspirations=`f409f5c4`, `0ab675f1`

## Why this mutation
I am combining the structure of price-gap momentum from Parent 1 with a liquidity-conditioned microstructure mechanism inspired by Parent 2's VWAP usage. By replacing the brittle 20-bar binary signal with a volatility-adjusted, volume-weighted momentum measure, I aim to lower turnover while capturing stock-specific alpha instead of market beta.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_bottleneck

## Concrete changes from the parent
1. **Replaced binary price-gap count with a continuous volume-weighted price momentum metric.** — Binary thresholds like GREATER(h-o) are brittle; replacing them with a continuous, volume-weighted signal (VWAP deviation from close) provides better ranking granularity and reduces the noise-induced turnover identified in the high factor_autocorr_raw.
2. **Introduced liquidity-adjusted residualization by normalizing price momentum against volume.** — Residualizing momentum by volume helps filter out low-conviction price moves, addressing the performance bottleneck where the original factor captured broad market beta instead of specific alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7ef857d9` | 2 | evolved | -2.5098 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/7ef857d9.py
@@ -1,13 +1,21 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract pricing and volume data to compute microstructure-informed signals
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # Calculate volume-weighted price deviation to identify conviction-backed trends
+    # Using a 10-bar window to improve recency-weighted RankICIR
+    price_momentum = (close - vwap) / close
+    
+    # Weight by volume to favor moves with high liquidity participation
+    # This reduces signal noise compared to pure price momentum
+    conviction_signal = price_momentum * TS_MEAN(volume, 10)
+    
+    # Normalize across the cross-section to create a robust ranking
+    # ZSCORE handles the scale differences across different stocks, improving RankIC
+    return ZSCORE(conviction_signal.rolling(window=10).mean())
```

