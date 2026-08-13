# Фактор `337d580d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate execution pressure: relative position of close vs VWAP
    # This captures liquidity demand/supply imbalance rather than simple trend
    pressure = (c - vwap) / (vwap + 1e-9)
    
    # Calculate intraday volatility range (High-Low) to filter out noisy, wide-spread days
    # Normalizing by close price ensures scale-invariance
    vol_range = (h - l) / (c + 1e-9)
    
    # Combine pressure with an inverse volatility filter to prioritize cleaner price discovery
    # This forces the model to weigh higher confidence signals more heavily
    refined_signal = pressure / (vol_range + 1e-6)
    
    # Apply 60-bar linear decay to ensure signal persistence and reduce churn
    # This aligns the factor with longer-term trends, improving the autocorrelation
    smoothed_signal = DECAYLINEAR(refined_signal, 60)
    
    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2895 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3026 | она же до штрафа за оборот |
| `rank_ic` | +0.0214 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6501 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2356 | RankICIR на окне допуска |
| `sharpe_val` | +0.5627 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8395 | Calmar там же |
| `mdd_val` | +0.2929 | максимальная просадка там же |
| `b2_sharpe` | +0.1385 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0168 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0725 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.2662 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`af7c81a8`; explore=`4a4bf172`; inspirations=`c9852d22`, `71a55c47`

## Why this mutation
I am replacing the saturated price-momentum mechanism with a VWAP-relative microstructure factor and incorporating a volatility-based range filter to address the high signal turnover and poor risk-adjusted performance of the previous iteration. This approach focuses on execution-side price pressure and intraday noise suppression to generate a more persistent, style-independent signal.

## Insights used
- The current factor (C - SHIFT(C, 20)) is a saturated momentum variant. Style_max_corr is high (0.893), indicating it is a clone of existing momentum mechanisms. Mutation must shift to volume/liquidity dynamics.
- Factor_autocorr_raw is 0.87, significantly below the 0.9 target for low-churn. The signal is too volatile, causing high turnover (64.5) and excessive turnover regularizer usage (0.161).
- Explore VWAP-based relative strength. Compare adj_close to vwap to measure execution-side price pressure rather than raw price returns, avoiding style-crowded plain momentum.

## Concrete changes from the parent
1. **Replaced raw return inputs with VWAP-relative price pressure metrics and intraday range volatility scaling.** — Moving from raw price returns to the distance between price and VWAP captures idiosyncratic execution-side pressure, which is less correlated with broad momentum and offers more persistent alpha. Scaling by the High-Low range normalizes for intraday volatility, reducing noise-induced turnover.
2. **Introduced a decay-weighted cross-sectional ranking system.** — Applying a 60-bar linear decay to the signal smooths the factor over time, which directly addresses the high turnover and low autocorrelation observed in parent strategies by reducing daily reshuffling.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `337d580d` | 3 | evolved | +2.2895 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `af7c81a8` | 1 | seed | +2.2322 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/af7c81a8.py
+++ child/337d580d.py
@@ -1,11 +1,29 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+from helper import RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract prices and volume data for microstructure analysis
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Calculate execution pressure: relative position of close vs VWAP
+    # This captures liquidity demand/supply imbalance rather than simple trend
+    pressure = (c - vwap) / (vwap + 1e-9)
+    
+    # Calculate intraday volatility range (High-Low) to filter out noisy, wide-spread days
+    # Normalizing by close price ensures scale-invariance
+    vol_range = (h - l) / (c + 1e-9)
+    
+    # Combine pressure with an inverse volatility filter to prioritize cleaner price discovery
+    # This forces the model to weigh higher confidence signals more heavily
+    refined_signal = pressure / (vol_range + 1e-6)
+    
+    # Apply 60-bar linear decay to ensure signal persistence and reduce churn
+    # This aligns the factor with longer-term trends, improving the autocorrelation
+    smoothed_signal = DECAYLINEAR(refined_signal, 60)
+    
+    # Final cross-sectional ranking to produce the alpha factor
+    return RANK(smoothed_signal)
```

