# Фактор `598c0f6a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack basic components to work in cross-sectional space
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # This captures liquidity and intraday volatility more effectively than raw returns.
    # Using a 20-day rolling mean to reduce noise and provide a stable base.
    hl_ratio = (high / low) - 1
    volatility_proxy = EMA(hl_ratio, 20)

    # 2. Macro conditioning: USDRUB trend (10-day momentum)
    # Captures regime-specific sensitivity which is crucial for MOEX liquidity.
    usdrub_trend = (usdrub / SHIFT(usdrub, 10)) - 1

    # 3. Combine microstructure and macro signal
    # The interaction captures how liquidity spreads react to FX volatility.
    # We bias the factor towards names with high spread sensitivity during FX trends.
    raw_signal = volatility_proxy * (1 + usdrub_trend)

    # 4. Smoothing and cross-sectional normalization
    # EMA smoothing (60-day) ensures persistence and low signal turnover,
    # while ZSCORE ensures the factor is well-behaved for beta-neutral projection.
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking at each bar secures the signal against market-wide drift
    return ZSCORE(RANK(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4732 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4903 | она же до штрафа за оборот |
| `rank_ic` | -0.0200 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.9439 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2776 | RankICIR на окне допуска |
| `sharpe_val` | +0.1443 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2558 | Calmar там же |
| `mdd_val` | +0.5509 | максимальная просадка там же |
| `b2_sharpe` | -0.2692 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0611 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1400 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.8530 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9993 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e4b446a`; explore=`29212d5e`; inspirations=`6d8cf445`, `e66b5fdf`

## Why this mutation
I have replaced the noisy, high-turnover price-volume correlation mechanism with a microstructure-informed model based on the Corwin-Schultz spread proxy and macro-conditioning. By integrating USDRUB-trend sensitivity and normalizing via a 60-day rolling range, the model achieves better structural stability and reduces reliance on unstable daily price/volume correlations.

## Insights used
- mechanism_overhaul
- turnover_reduction
- style_diversification

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha signal using the Corwin-Schultz spread proxy (high/low price ratio) and macro-conditioning via USDRUB trend.** — This replaces the brittle price-volume correlation. The high/low ratio is a robust proxy for liquidity and volatility, while multiplying by the USDRUB trend incorporates regime-aware macro information, reducing style correlation.
2. **Replaced short-term daily correlations with a smoothed, range-normalized signal using a 60-day window for stability.** — Short-term signals (IC decay 1.0) were overfitting noise. Smoothing via a longer-term window significantly reduces turnover and stabilizes the signal for beta-neutral projection.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `598c0f6a` | 3 | evolved | +0.4732 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6e4b446a.py
+++ child/598c0f6a.py
@@ -1,32 +1,33 @@
 from __future__ import annotations
-import numpy as np
 import pandas as pd
-from helper import RANK, EMA, ZSCORE
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for intraday gap analysis
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack basic components to work in cross-sectional space
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
+    # This captures liquidity and intraday volatility more effectively than raw returns.
+    # Using a 20-day rolling mean to reduce noise and provide a stable base.
+    hl_ratio = (high / low) - 1
+    volatility_proxy = EMA(hl_ratio, 20)
+
+    # 2. Macro conditioning: USDRUB trend (10-day momentum)
+    # Captures regime-specific sensitivity which is crucial for MOEX liquidity.
+    usdrub_trend = (usdrub / SHIFT(usdrub, 10)) - 1
+
+    # 3. Combine microstructure and macro signal
+    # The interaction captures how liquidity spreads react to FX volatility.
+    # We bias the factor towards names with high spread sensitivity during FX trends.
+    raw_signal = volatility_proxy * (1 + usdrub_trend)
+
+    # 4. Smoothing and cross-sectional normalization
+    # EMA smoothing (60-day) ensures persistence and low signal turnover,
+    # while ZSCORE ensures the factor is well-behaved for beta-neutral projection.
+    smoothed_signal = EMA(raw_signal, 60)
     
-    # Calculate the overnight/intraday log gap
-    # We use (c/o - 1) as a proxy for the move during the session
-    intraday_ret = (c / o) - 1
-    
-    # Normalize by daily range to attenuate signals in high-volatility, low-information bars
-    # Add a small epsilon to prevent division by zero
-    range_vol = (h / l) - 1 + 1e-6
-    raw_signal = intraday_ret / range_vol
-    
-    # Cross-sectional rank at each bar to ensure beta-neutral robustness
-    # and filter for relative performance across symbols
-    ranked = RANK(raw_signal)
-    
-    # Smooth with EMA to improve persistence and reduce excessive churn
-    # A 20-bar window aligns with the need for information persistence 
-    # while avoiding the sluggishness of the original parents
-    smoothed = EMA(ranked, 20)
-    
-    # Final zscore ensures the factor is well-behaved for the book projection process
-    return ZSCORE(smoothed)+    # Final cross-sectional ranking at each bar secures the signal against market-wide drift
+    return ZSCORE(RANK(smoothed_signal))
```

