# Фактор `a166c2c2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for infrastructure calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate Corwin-Schultz spread proxy: uses log-high/low ratios to infer bid-ask spread
    # This captures microstructure friction more robustly than raw volume
    h_lo = (np.log(h / lo))**2
    spread_proxy = EMA(h_lo, 5) # Smoothed spread proxy
    
    # Calculate price channel position for trend identification
    # Using a 20-day window for more stability
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # Normalize components to dampen outliers and stabilize interaction
    norm_spread = RANK(spread_proxy)
    norm_pos = RANK(pos)
    
    # Raw signal: interaction between spread (liquidity risk) and price position (trend)
    # We use a positive correlation to capture the underlying beta-residual return edge
    raw_signal = TS_CORR(norm_pos, norm_spread, 10)
    
    # Macro-conditioned tilt: scale signal by the sign of the 252-day USDRUB trend
    # This helps adjust the mechanism to regime-specific edges
    regime_filter = SIGN(usdrub - usdrub.shift(252))
    final_signal = raw_signal * regime_filter
    
    # Apply linear decay with 30-bar window to reduce turnover and penalize noise
    # This addresses the signal_turnover_ann penalty while maintaining persistence
    return DECAYLINEAR(final_signal, 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3441 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2735 | она же до штрафа за оборот |
| `rank_ic` | -0.0027 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.1588 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1514 | RankICIR на окне допуска |
| `sharpe_val` | -0.4211 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0545 | Calmar там же |
| `mdd_val` | +0.4204 | максимальная просадка там же |
| `b2_sharpe` | -1.4910 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1601 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0152 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.2575 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9878 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8550 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6d024b73`; explore=`edcfa87a`; inspirations=`ce84ef55`, `6437c33f`

## Why this mutation
This mutation preserves the microstructure friction analysis (Corwin-Schultz spread) from Parent 2 while addressing the identified turnover and consistency weaknesses. By incorporating a macro-conditioned regime flip and normalizing components with rank-normalization, we target both the high autocorrelation and the inconsistent performance across time blocks.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Introduced a regime-adaptive scaling factor using the sign of the 252-day USDRUB trend.** — This macro-conditioned tilt helps adjust the signal to different currency and market regimes, addressing the poor martin_recency score by providing a structural filter for market conditions.
2. **Applied cross-sectional rank-normalization to individual signal components before combining.** — Rank-normalization mitigates outlier impact and ensures that the combination of spread proxies and trend position is stable, improving the underlying RankIC consistency.
3. **Increased signal smoothing from a 10-bar EMA to a 30-bar DECAYLINEAR.** — Increasing the decay horizon addresses the signal_turnover_ann penalty identified in lineage by reducing noise-driven churn while keeping the signal responsive to structural regime changes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a166c2c2` | 4 | evolved | -0.3441 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6d024b73.py
+++ child/a166c2c2.py
@@ -1,13 +1,38 @@
-"""Alpha158 RSV30: where the close sits in the 30-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-
+import numpy as np
+from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (c - TS_MIN(lo, 30)) / (TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices for infrastructure calculation
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # Calculate Corwin-Schultz spread proxy: uses log-high/low ratios to infer bid-ask spread
+    # This captures microstructure friction more robustly than raw volume
+    h_lo = (np.log(h / lo))**2
+    spread_proxy = EMA(h_lo, 5) # Smoothed spread proxy
+    
+    # Calculate price channel position for trend identification
+    # Using a 20-day window for more stability
+    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
+    pos = (c - TS_MIN(lo, 20)) / rng
+    
+    # Normalize components to dampen outliers and stabilize interaction
+    norm_spread = RANK(spread_proxy)
+    norm_pos = RANK(pos)
+    
+    # Raw signal: interaction between spread (liquidity risk) and price position (trend)
+    # We use a positive correlation to capture the underlying beta-residual return edge
+    raw_signal = TS_CORR(norm_pos, norm_spread, 10)
+    
+    # Macro-conditioned tilt: scale signal by the sign of the 252-day USDRUB trend
+    # This helps adjust the mechanism to regime-specific edges
+    regime_filter = SIGN(usdrub - usdrub.shift(252))
+    final_signal = raw_signal * regime_filter
+    
+    # Apply linear decay with 30-bar window to reduce turnover and penalize noise
+    # This addresses the signal_turnover_ann penalty while maintaining persistence
+    return DECAYLINEAR(final_signal, 30)
```

