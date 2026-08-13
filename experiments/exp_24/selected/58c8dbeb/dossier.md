# Фактор `58c8dbeb` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Price divergence (microstructure pressure): close vs VWAP
    # Captured as the relative difference to assess execution pressure
    div = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-based pressure weight
    # High turnover relative to volume indicates intense liquidity-constrained price discovery
    vol_weight = val / (vol + 1e-9)
    
    # Combined signal: Interaction of price divergence and volume-weighted intensity
    # Normalizing by cross-sectional ZSCORE to ensure stable ranking across disparate price levels
    raw_signal = ZSCORE(div * vol_weight)

    # 3. Apply DECAYLINEAR to smooth the signal and reduce turnover
    # Expanding the decay window to 60 bars to prioritize information longevity and reduce rank churn
    smoothed_factor = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7980 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8762 | она же до штрафа за оборот |
| `rank_ic` | +0.0134 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9295 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1495 | RankICIR на окне допуска |
| `sharpe_val` | +0.0813 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3392 | Calmar там же |
| `mdd_val` | +0.4084 | максимальная просадка там же |
| `b2_sharpe` | -0.6817 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1013 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0335 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.2481 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9609 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`8a90f8b8`; explore=`4af5ad43`; inspirations=`6c99b1f0`, `b63cacf7`

## Why this mutation
I am combining microstructure price-volume divergence with a volatility-weighted decay mechanism to address the high turnover and low information horizon observed in the lineage. By replacing the brittle 250-bar REGBETA with a simpler, more responsive price-volume pressure signal, I aim to improve signal quality while maintaining market-neutral properties through cross-sectional ranking.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Implemented a liquidity-aware price pressure factor combining VWAP-divergence with volume-based scaling.** — VWAP-divergence captures microstructure execution bias, while volume-based scaling (turnover ratio) weights the signal toward more reliable liquidity regimes, reducing noise.
2. **Introduced a 60-bar decay-weighted smoothing mechanism for the raw signal.** — Extending the smoothing window from 10 to 60 bars stabilizes the rank signals, significantly reducing the turnover penalty which was the primary drag on the fitness of recent mutations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `58c8dbeb` | 4 | evolved | +0.7980 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8a90f8b8` | 1 | seed | +1.9598 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8a90f8b8.py
+++ child/58c8dbeb.py
@@ -1,11 +1,29 @@
-"""Alpha158 RANK30: percentile of the current close within its trailing 30 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+from helper import RANK, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 30)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract inputs for microstructure analysis
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # 1. Price divergence (microstructure pressure): close vs VWAP
+    # Captured as the relative difference to assess execution pressure
+    div = (c - vwap) / (vwap + 1e-9)
+
+    # 2. Volume-based pressure weight
+    # High turnover relative to volume indicates intense liquidity-constrained price discovery
+    vol_weight = val / (vol + 1e-9)
+    
+    # Combined signal: Interaction of price divergence and volume-weighted intensity
+    # Normalizing by cross-sectional ZSCORE to ensure stable ranking across disparate price levels
+    raw_signal = ZSCORE(div * vol_weight)
+
+    # 3. Apply DECAYLINEAR to smooth the signal and reduce turnover
+    # Expanding the decay window to 60 bars to prioritize information longevity and reduce rank churn
+    smoothed_factor = DECAYLINEAR(raw_signal, 60)
+
+    # Return final cross-sectional rank for long-only book eligibility
+    return RANK(smoothed_factor)
```

