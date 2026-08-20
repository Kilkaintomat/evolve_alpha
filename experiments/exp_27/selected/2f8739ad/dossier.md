# Фактор `2f8739ad` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Overnight Gap: Core short-term alpha signal
    # Measures the reaction to news/information flow overnight
    gap = (o / c_prev) - 1
    
    # 2. Parkinson Volatility: Measure of recent microstructure friction
    # Use high/low ratio to proxy volatility instead of returning to price-based measures
    parkinson_vol = (np.log(h / l) ** 2).rolling(5).mean()
    
    # 3. Interaction Mechanism: Gap modulated by inverse volatility
    # Alpha is stronger when volatility is low, as information is reflected more accurately
    # We use a 1/(vol + epsilon) to capture the precision of the gap signal
    raw_signal = gap / (parkinson_vol + 1e-6)
    
    # 4. Cross-sectional normalization
    # Using a 5-bar rolling ZSCORE to maintain signal adaptation without aggressive smoothing
    # This replaces the DECAYLINEAR, keeping the signal responsive but normalized
    return ZSCORE(raw_signal.rolling(5).mean())
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.8209 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.5274 | она же до штрафа за оборот |
| `rank_ic` | +0.0100 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6796 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1727 | RankICIR на окне допуска |
| `sharpe_val` | +0.8296 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2458 | Calmar там же |
| `mdd_val` | +0.2589 | максимальная просадка там же |
| `b2_sharpe` | +2.0910 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2605 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0215 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +117.3963 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7955 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9985 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3fd93053`; explore=`01d282c5`; inspirations=`e466e03f`, `0871ee5e`

## Why this mutation
The parent factor suffered from extreme rank autocorrelation (0.987) and an inability to capture short-term alpha due to over-smoothing. I reconstructed the mechanism using a volatility-adjusted overnight gap and high-low range-based liquidity, removing the redundant DECAYLINEAR smoothing to allow faster adaptation to microstructure frictions.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- [threshold_tuning][harmful][high]: The IC decay horizon is 1.0, suggesting the alpha is purely short-term, yet the signal is heavily smoothed. Mutation should remove DECAYLINEAR to capture immediate microstructure alpha.
- [mechanism_shift][harmful][high]: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.

## Concrete changes from the parent
1. **Replaced the additive signal composite with an interaction-based mechanism that modulates overnight gap returns by local volatility (Parkinson range).** — Interacting the gap signal with volatility allows the factor to distinguish between information-driven gaps and noise-driven volatility, improving the signal-to-noise ratio in the cross-section.
2. **Removed temporal smoothing (DECAYLINEAR) and replaced it with a short-horizon (5-bar) rolling ZSCORE.** — Smoothing was killing the predictive horizon; a shorter, local normalization preserves the ephemeral alpha detected by the overnight gap mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2f8739ad` | 30 | evolved | -4.8209 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3fd93053` | 11 | evolved | -1.3483 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3fd93053.py
+++ child/2f8739ad.py
@@ -1,33 +1,30 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT
+from helper import RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
-    close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = close.pct_change()
-
-    # 1. Microstructure component: Corwin-Schultz spread proxy
-    # Captures liquidity premium; log range is a more robust volatility estimator than standard returns
-    log_range = np.log(high / low).clip(lower=1e-6)**2
-    micro_signal = log_range.rolling(20).mean()
-
-    # 2. Market regime gate: 40-day return correlation to market
-    # More stable than rolling signs, avoids frequent signal flips and reduces churn
-    regime_gate = CORR(ret, mkt_ret, 40)
-
-    # 3. Composite signal: interaction between microstructure and regime
-    # Scales the liquidity signal by assets sensitivity to general market moves
-    raw_signal = micro_signal * (1 + regime_gate)
-
-    # 4. Smoothing: 120-day decay to match the 126-bar fitness block duration
-    # High smoothing is essential to reduce the turnover penalty given the 3bp cost
-    smoothed = DECAYLINEAR(raw_signal, 120)
-
-    # 5. Cross-sectional transformation: ZSCORE to preserve relative signal strength
-    # ZSCORE is often superior to RANK for beta-neutral projection stability
-    return ZSCORE(smoothed)+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c_prev = c.shift(1)
+    
+    # 1. Overnight Gap: Core short-term alpha signal
+    # Measures the reaction to news/information flow overnight
+    gap = (o / c_prev) - 1
+    
+    # 2. Parkinson Volatility: Measure of recent microstructure friction
+    # Use high/low ratio to proxy volatility instead of returning to price-based measures
+    parkinson_vol = (np.log(h / l) ** 2).rolling(5).mean()
+    
+    # 3. Interaction Mechanism: Gap modulated by inverse volatility
+    # Alpha is stronger when volatility is low, as information is reflected more accurately
+    # We use a 1/(vol + epsilon) to capture the precision of the gap signal
+    raw_signal = gap / (parkinson_vol + 1e-6)
+    
+    # 4. Cross-sectional normalization
+    # Using a 5-bar rolling ZSCORE to maintain signal adaptation without aggressive smoothing
+    # This replaces the DECAYLINEAR, keeping the signal responsive but normalized
+    return ZSCORE(raw_signal.rolling(5).mean())
```

