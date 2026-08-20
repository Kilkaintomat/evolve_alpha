# Фактор `126a741f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume fields for microstructure analysis
    # Using adj_close for return-based metrics, vwap for liquidity pressure
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Calculate VWAP deviation: (Price / VWAP) - 1
    # This captures short-term price pressure relative to liquidity provided
    vwap_pressure = (c / vwap.replace(0, float('nan'))) - 1

    # Smooth the pressure signal over a 20-day window to reduce noise and turnover
    # DECAYLINEAR gives more weight to recent observations while providing stability
    smoothed_alpha = DECAYLINEAR(vwap_pressure, 20)

    # Cross-sectional ranking to produce the alpha factor
    # Applying ZSCORE after ranking enhances tail separation
    final_factor = ZSCORE(RANK(smoothed_alpha))

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0163 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0294 | она же до штрафа за оборот |
| `rank_ic` | +0.0203 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9980 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2044 | RankICIR на окне допуска |
| `sharpe_val` | +0.4461 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7601 | Calmar там же |
| `mdd_val` | +0.2925 | максимальная просадка там же |
| `b2_sharpe` | +0.2883 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0420 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0422 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.2475 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c1e1f625`; explore=`a8c7b0de`; inspirations=`a3b654bd`, `12ee5c23`

## Why this mutation
The mutation combines the high-quality price-volume interplay with liquidity-based microstructure anomalies to exit the overcrowded momentum family. By incorporating intraday volume-to-value pressure and smoothing the signal to reduce turnover, we aim to improve risk-adjusted returns and stability, directly addressing the negative Martin ratio and high turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor is a standard TS_RANK(close, 30), which is a saturated momentum/reversal clone.
- [turnover_regularization][beneficial][medium]: High signal turnover (101.3) significantly penalizes fitness. Increase moving average windows or apply DECAYLINEAR.
- [mechanism_innovation][neutral][high]: Introduce intraday microstructure features like VWAP-to-close deviation.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure signal (VWAP deviation).** — This mechanism captures liquidity-driven microstructure anomalies where price deviates from the volume-weighted average, providing a distinct source of alpha from simple momentum.
2. **Applied DECAYLINEAR(..., 20) for smoother cross-sectional ranking.** — Smoothing the signal reduces extreme daily rank flips, significantly lowering turnover penalties and improving the stability of the long-only book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `126a741f` | 2 | evolved | +2.0163 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c1e1f625` | 1 | seed | +1.4879 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c1e1f625.py
+++ child/126a741f.py
@@ -1,11 +1,24 @@
-"""Alpha158 RANK30: percentile of the current close within its trailing 30 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+from helper import DECAYLINEAR, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 30)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary price and volume fields for microstructure analysis
+    # Using adj_close for return-based metrics, vwap for liquidity pressure
+    c = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # Calculate VWAP deviation: (Price / VWAP) - 1
+    # This captures short-term price pressure relative to liquidity provided
+    vwap_pressure = (c / vwap.replace(0, float('nan'))) - 1
+
+    # Smooth the pressure signal over a 20-day window to reduce noise and turnover
+    # DECAYLINEAR gives more weight to recent observations while providing stability
+    smoothed_alpha = DECAYLINEAR(vwap_pressure, 20)
+
+    # Cross-sectional ranking to produce the alpha factor
+    # Applying ZSCORE after ranking enhances tail separation
+    final_factor = ZSCORE(RANK(smoothed_alpha))
+
+    return final_factor
```

