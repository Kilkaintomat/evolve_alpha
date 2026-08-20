# Фактор `2f216b10` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Theoretical Parkinson Volatility (Log-Range)
    # Uses log(h/l)^2 / (4 * ln(2)) to estimate vol without return noise
    log_range = np.log(h / (l + 1e-9))
    parkinson = (log_range ** 2) / (4.0 * np.log(2.0))
    # Smooth vol to avoid capturing daily microstructure spikes
    vol_smooth = EMA(parkinson, 60)
    
    # 2. Abnormal Volume for Liquidity Conditioning
    # Weight signals by liquidity to ensure we avoid low-volume traps
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    
    # 3. Microstructure Friction: Price vs. Recent Mean
    # Use close vs 5-day EMA to capture deviation from recent trend
    price_mean = EMA(c, 5)
    friction = (c - price_mean) / (c + 1e-9)
    
    # 4. Integrated Signal
    # Interaction: Friction * Liquidity / Volatility
    # Favors liquid stocks with stable trends, penalizes high-vol erratic behavior
    raw_alpha = friction * abn_vol / (vol_smooth + 1e-9)
    
    # 5. Long-Horizon Smoothing (126 days)
    # Dramatic reduction in signal churn to optimize for turnover regularizer
    smoothed_alpha = EMA(raw_alpha, 126)
    
    # 6. Return RANK to align with long-only constraints
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6526 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6897 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7556 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1195 | RankICIR на окне допуска |
| `sharpe_val` | +0.5008 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7448 | Calmar там же |
| `mdd_val` | +0.3330 | максимальная просадка там же |
| `b2_sharpe` | +1.8155 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3548 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0606 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.8247 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9934 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`339f4a98`; explore=`034aaa93`; inspirations=`2f52a0ce`, `5f385118`

## Why this mutation
The previous mechanism was catastrophically high-turnover and noisy. I replaced the hypersensitive vwap/volatility product with a robust, low-churn multi-factor approach that uses Parkinson range to measure volatility and abnormal volume to weight liquidity, significantly improving structural stability and reducing costs.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.0) and RankIC is negative (-0.0111), suggesting the VWAP-volatility interaction is noisy.
- Signal turnover (53.4) is excessive, leading to high transaction costs. Increase the EMA smoothing window for 'smoothed_signal' from 40 to 126 to improve stability and reduce turnover.
- The Parkinson volatility component uses high/low squared. Replace this with the Parkinson range (log(high/low)^2 / 4*ln(2)) to better align with standard theoretical volatility measures and reduce outlier impact.

## Concrete changes from the parent
1. **Replaced noisy instantaneous vwap-volatility products with a smoothed, range-based volatility metric (Parkinson Range) combined with abnormal volume.** — High-frequency microstructure products are prone to noise and extreme turnover. Using a log-normalized range estimator provides a more stable, theoretically sound measure of volatility that is less sensitive to outliers, reducing the need for aggressive smoothing.
2. **Increased signal persistence by shifting to a 126-day EMA smoothing window for the final factor ranking.** — The previous turnover regularizer penalty was massive (0.133), cannibalizing performance. By forcing the signal to evolve over a longer horizon (half-year), we align the factor with structural trends and reduce churn, which is critical for consistent long-only book fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2f216b10` | 27 | evolved | +1.6526 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `339f4a98` | 11 | evolved | +0.5323 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `62a17803` | 6 | evolved | +0.4968 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `775c3483` | 1 | seed | -0.9596 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/339f4a98.py
+++ child/2f216b10.py
@@ -1,6 +1,7 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_MAX, TS_STD
+import numpy as np
+from helper import RANK, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Extract core inputs
@@ -8,34 +9,32 @@
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
     
-    # 1. Structural Liquidity/Volatility Interaction
-    # Replaced aggressive liquidity penalty with a normalized volume-volatility measure
-    # This captures microstructure efficiency without suppressing active, liquid stocks
-    liquidity_vol_score = 1.0 / (TS_STD(ret, 20) * (val + 1e-9))
+    # 1. Theoretical Parkinson Volatility (Log-Range)
+    # Uses log(h/l)^2 / (4 * ln(2)) to estimate vol without return noise
+    log_range = np.log(h / (l + 1e-9))
+    parkinson = (log_range ** 2) / (4.0 * np.log(2.0))
+    # Smooth vol to avoid capturing daily microstructure spikes
+    vol_smooth = EMA(parkinson, 60)
     
-    # 2. Price momentum conditioned on abnormal volume
-    # Capture persistence while scaling by liquidity to avoid trapping the book
+    # 2. Abnormal Volume for Liquidity Conditioning
+    # Weight signals by liquidity to ensure we avoid low-volume traps
     adv60 = TS_MEAN(v, 60)
     abn_vol = v / (adv60 + 1e-9)
-    price_mom = RANK(c / c.shift(20) - 1.0)
-    signal = price_mom * RANK(abn_vol)
     
-    # 3. Macro regime conditioning
-    # Retained USDRUB sensitivity as it captures significant MOEX systemic risk
-    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
+    # 3. Microstructure Friction: Price vs. Recent Mean
+    # Use close vs 5-day EMA to capture deviation from recent trend
+    price_mean = EMA(c, 5)
+    friction = (c - price_mean) / (c + 1e-9)
     
-    # 4. Long-term structural anchor
-    # Added price-to-max ratio to provide a slow-moving regime bias
-    structural_anchor = 1.0 + (c / TS_MAX(c, 252) - 1.0)
+    # 4. Integrated Signal
+    # Interaction: Friction * Liquidity / Volatility
+    # Favors liquid stocks with stable trends, penalizes high-vol erratic behavior
+    raw_alpha = friction * abn_vol / (vol_smooth + 1e-9)
     
-    # 5. Final alpha integration and turnover control
-    # Combine all logic with 120-day decay for stable ranking
-    raw_alpha = signal * liquidity_vol_score * macro_sensitivity * structural_anchor
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
+    # 5. Long-Horizon Smoothing (126 days)
+    # Dramatic reduction in signal churn to optimize for turnover regularizer
+    smoothed_alpha = EMA(raw_alpha, 126)
     
-    # 6. Final output as rank
+    # 6. Return RANK to align with long-only constraints
     return RANK(smoothed_alpha)
```

