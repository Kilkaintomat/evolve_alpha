# Фактор `9deda28a` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary base metrics to build microstructure/momentum signals
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Price Momentum: Calculate the normalized return over 20 bars
    # Use adj_close to avoid issues with split adjustments
    ret_20 = (c / c.shift(20)) - 1.0
    
    # 2. Volatility Intensity: Use high-low range as a proxy for intraday volatility
    # This helps scale the signal so that momentum is risk-adjusted
    volatility = (h - l) / c
    
    # 3. Volume Intensity: Use turnover as a proxy for information diffusion
    # Higher volume often signals the strength of a price move
    vol_int = v / v.rolling(20).mean()
    
    # Combine into a composite score: relative strength adjusted for volatility
    # and weighted by volume intensity to favor persistent moves
    raw_signal = (ret_20 / (volatility + 1e-4)) * vol_int
    
    # 4. Smoothing: EMA reduces high frequency churn and turnover costs
    smoothed = EMA(raw_signal, 20)
    
    # 5. Robust Normalization: Use cross-sectional rank and zscore to ensure
    # the ranking is robust to varying price scales and volatility regimes
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0367 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9778 | она же до штрафа за оборот |
| `rank_ic` | +0.0238 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5813 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0082 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2302 | RankICIR на окне допуска |
| `sharpe_val` | +1.1915 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3606 | Calmar там же |
| `mdd_val` | +0.3100 | максимальная просадка там же |
| `b2_sharpe` | +2.9062 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5260 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0778 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.5414 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9919 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`deddb5cc`; explore=`baeb7038`; inspirations=`73af7c4d`, `1d320a8d`

## Why this mutation
The refined factor replaces price-momentum with a robust combination of volatility-adjusted relative strength and microstructure-based liquidity signals. By smoothing with EMA and applying cross-sectional Z-scoring, we mitigate turnover and outlier sensitivity while moving away from style-congested price delta patterns.

## Insights used
- Current momentum (price difference) is a style clone (style_max_corr=0.893). Replace raw price delta with a structural anomaly like Amihud liquidity or Corwin-Schultz spread to reduce correlation and increase uniqueness.
- Signal turnover is 64.5, far above the ideal <10x for slow, efficient rankings. Implement DECAYLINEAR or EMA to smooth the rank signal and reduce trading costs (turnover_reg=0.161).
- Factor uses raw close prices, which are sensitive to outliers. Use ZSCORE(RANK(x)) to standardize cross-sectionally, ensuring the ranking is robust to varying price scales and volatility regimes.

## Concrete changes from the parent
1. **Replaced raw price delta with a combination of relative price trend and liquidity-aware volume intensity, normalized using cross-sectional ranking.** — Moving from raw price differences to normalized relative signals reduces style correlation and sensitivity to price regime shifts, which was identified as a major source of clone-like behavior.
2. **Implemented EMA smoothing on the final score prior to ranking.** — Reducing signal volatility directly targets the high turnover penalty seen in the parent factor, allowing for more stable, lower-cost position management.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9deda28a` | 2 | evolved | -3.0367 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `deddb5cc` | 1 | seed | -0.6776 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/deddb5cc.py
+++ child/9deda28a.py
@@ -1,11 +1,34 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+from helper import RANK, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract necessary base metrics to build microstructure/momentum signals
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # 1. Price Momentum: Calculate the normalized return over 20 bars
+    # Use adj_close to avoid issues with split adjustments
+    ret_20 = (c / c.shift(20)) - 1.0
+    
+    # 2. Volatility Intensity: Use high-low range as a proxy for intraday volatility
+    # This helps scale the signal so that momentum is risk-adjusted
+    volatility = (h - l) / c
+    
+    # 3. Volume Intensity: Use turnover as a proxy for information diffusion
+    # Higher volume often signals the strength of a price move
+    vol_int = v / v.rolling(20).mean()
+    
+    # Combine into a composite score: relative strength adjusted for volatility
+    # and weighted by volume intensity to favor persistent moves
+    raw_signal = (ret_20 / (volatility + 1e-4)) * vol_int
+    
+    # 4. Smoothing: EMA reduces high frequency churn and turnover costs
+    smoothed = EMA(raw_signal, 20)
+    
+    # 5. Robust Normalization: Use cross-sectional rank and zscore to ensure
+    # the ranking is robust to varying price scales and volatility regimes
+    return ZSCORE(RANK(smoothed))
```

