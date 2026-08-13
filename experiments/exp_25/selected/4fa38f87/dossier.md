# Фактор `4fa38f87` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices necessary for range-based microstructure signals
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Parkinson volatility proxy: (High - Low) / Close
    # This captures intraday range and volatility, providing structural signals independent of price momentum.
    parkinson_vol = (h - l) / (c + 1e-9)
    
    # Smoothing the signal to reduce daily churn and meet the target turnover range (approx 10x annualized).
    # A long-horizon decay ensures we only trade on persistent volatility anomalies.
    smoothed_vol = DECAYLINEAR(parkinson_vol, 60)
    
    # Return the cross-sectional rank of the signal to ensure consistent book weighting and neutrality.
    # Using RANK keeps the factor bounded and prevents outlier influence on the long-only book.
    return RANK(smoothed_vol)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6775 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7145 | она же до штрафа за оборот |
| `rank_ic` | -0.0190 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.2095 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2863 | RankICIR на окне допуска |
| `sharpe_val` | -0.1084 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0981 | Calmar там же |
| `mdd_val` | +0.5778 | максимальная просадка там же |
| `b2_sharpe` | -0.4831 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1004 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1430 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.7646 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9970 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9877 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c2984d`; explore=`f8ea28df`; inspirations=`6788978b`, `ac15bc39`

## Why this mutation
This factor replaces high-turnover price-recency logic with a more stable, microstructure-based signal using the Parkinson range volatility normalized by price. I introduced a time-series decay component to further dampen signal churn and align the factor with the target turnover profile, addressing the high-turnover penalty observed in the lineage.

## Insights used
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][rigid][medium]
- [signal_decorrelation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced price-recency IMAX with Parkinson-range volatility (High-Low / Close).** — Parkinson volatility captures intraday price range dynamics, which better represent microstructure stress and liquidity than raw price recency, leading to more robust alpha generation.
2. **Applied DECAYLINEAR smoothing with a 60-bar window.** — Heavy smoothing reduces the signal-to-noise ratio and forces the strategy to capture persistent structural alpha, significantly lowering turnover and the associated penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4fa38f87` | 2 | evolved | +0.6775 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c3c2984d` | 1 | seed | +1.1130 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c3c2984d.py
+++ child/4fa38f87.py
@@ -1,12 +1,21 @@
-"""GTJA #169: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import DECAYLINEAR, RANK, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 26), 10, 1)+    # Extract prices necessary for range-based microstructure signals
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    
+    # Parkinson volatility proxy: (High - Low) / Close
+    # This captures intraday range and volatility, providing structural signals independent of price momentum.
+    parkinson_vol = (h - l) / (c + 1e-9)
+    
+    # Smoothing the signal to reduce daily churn and meet the target turnover range (approx 10x annualized).
+    # A long-horizon decay ensures we only trade on persistent volatility anomalies.
+    smoothed_vol = DECAYLINEAR(parkinson_vol, 60)
+    
+    # Return the cross-sectional rank of the signal to ensure consistent book weighting and neutrality.
+    # Using RANK keeps the factor bounded and prevents outlier influence on the long-only book.
+    return RANK(smoothed_vol)
```

