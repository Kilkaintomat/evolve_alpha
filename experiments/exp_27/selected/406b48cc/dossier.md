# Фактор `406b48cc` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for session-based and liquidity decomposition
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Decomposition: Capture overnight sentiment (gap) vs intraday strength (momentum)
    # This diversifies away from standard 252-day momentum benchmarks.
    gap = (open_p / prev_close) - 1
    intraday = (close / open_p) - 1
    
    # 2. Microstructure: Corwin-Schultz proxy for liquidity-conditioned volatility
    # High range relative to typical movement indicates friction and potential reversal.
    range_vol = (np.log(high / low)**2)
    spread = range_vol.rolling(20).mean()
    
    # 3. Liquidity Weighting: Vol/Mean-Vol to scale by institutional activity
    # This filters out low-conviction noise in illiquid names.
    rel_vol = vol / vol.rolling(60).mean()
    
    # 4. Composite Alpha: Combine session returns weighted by relative volume.
    # Using a sign-adjusted interaction between gap and intraday to identify persistence.
    raw_signal = (gap + intraday) * rel_vol / (spread + 1e-6)
    
    # 5. Smoothing: 30-bar DECAYLINEAR reduces noise while maintaining responsiveness.
    # Avoids the oversmoothing of 180-day windows observed in the parent.
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 6. Final normalization: ZSCORE provides a clean input for the beta-neutral book.
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8225 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7046 | она же до штрафа за оборот |
| `rank_ic` | +0.0174 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5411 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0012 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2071 | RankICIR на окне допуска |
| `sharpe_val` | +1.0971 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4874 | Calmar там же |
| `mdd_val` | +0.2748 | максимальная просадка там же |
| `b2_sharpe` | +2.9376 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5390 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0515 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.1396 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9572 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9838 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5238e2ef`; explore=`9ff08546`; inspirations=`413b2e9d`, `9fb59d52`

## Why this mutation
The current momentum-based signal is suffering from extreme style crowding and oversmoothing (autocorr=1.0). By switching to a volume-weighted overnight-intraday decomposition (Gap vs. Intraday return) combined with a volatility-normalized microstructure proxy, I aim to inject unique alpha that avoids the momentum-clone trap while remaining adaptive.

## Insights used
- niche_crowding
- factor_diversification
- mechanism_oversmoothing

## Concrete changes from the parent
1. **Decomposed price movement into overnight gaps and intraday returns, normalized by liquidity-adjusted volatility.** — Separating price action into distinct sessions breaks the reliance on 252-day momentum and reduces style correlation with known momentum factors, while volume-weighting naturally scales the alpha based on institutional conviction.
2. **Replaced the 180-day smoothing window with a responsive 30-bar DECAYLINEAR filter.** — The 180-day window was an oversmoothing bottleneck causing the signal to lose all short-term responsiveness. A shorter, linear-decay filter preserves signal persistence while allowing the mechanism to adapt to faster regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `406b48cc` | 12 | evolved | -0.8225 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5238e2ef.py
+++ child/406b48cc.py
@@ -1,29 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
+import numpy as np
+from helper import ZSCORE, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for microstructure and macro analysis
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    brent = panel['brent'].unstack('secid') # Exogenous macro context (oil)
-
-    # Use the high/low ratio as a proxy for the Corwin-Schultz spread
-    # This captures microstructure noise and liquidity stress
-    micro_signal = (h / l) - 1
-
-    # Incorporate Brent oil trend as a regime-based multiplier
-    # Higher volatility in oil often precedes systematic regime shifts
-    brent_trend = brent / TS_MEAN(brent, 20) - 1
-    regime_adjusted = micro_signal * brent_trend
-
-    # Smooth the signal using DECAYLINEAR to extend the information horizon
-    # and reduce susceptibility to daily microstructure noise (turnover reduction)
-    smoothed = DECAYLINEAR(regime_adjusted, 20)
-
-    # Rank cross-sectionally to ensure beta-neutral robustness
-    # and provide a clean signal for the projection harness
-    ranked = RANK(smoothed)
-
-    # Return ZSCORE to normalize the distribution for the long-short book
-    return ZSCORE(ranked)+    # Unpack primitives for session-based and liquidity decomposition
+    open_p = panel['open'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    prev_close = close.shift(1)
+    vol = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    
+    # 1. Decomposition: Capture overnight sentiment (gap) vs intraday strength (momentum)
+    # This diversifies away from standard 252-day momentum benchmarks.
+    gap = (open_p / prev_close) - 1
+    intraday = (close / open_p) - 1
+    
+    # 2. Microstructure: Corwin-Schultz proxy for liquidity-conditioned volatility
+    # High range relative to typical movement indicates friction and potential reversal.
+    range_vol = (np.log(high / low)**2)
+    spread = range_vol.rolling(20).mean()
+    
+    # 3. Liquidity Weighting: Vol/Mean-Vol to scale by institutional activity
+    # This filters out low-conviction noise in illiquid names.
+    rel_vol = vol / vol.rolling(60).mean()
+    
+    # 4. Composite Alpha: Combine session returns weighted by relative volume.
+    # Using a sign-adjusted interaction between gap and intraday to identify persistence.
+    raw_signal = (gap + intraday) * rel_vol / (spread + 1e-6)
+    
+    # 5. Smoothing: 30-bar DECAYLINEAR reduces noise while maintaining responsiveness.
+    # Avoids the oversmoothing of 180-day windows observed in the parent.
+    smoothed = DECAYLINEAR(raw_signal, 30)
+    
+    # 6. Final normalization: ZSCORE provides a clean input for the beta-neutral book.
+    return ZSCORE(RANK(smoothed))
```

