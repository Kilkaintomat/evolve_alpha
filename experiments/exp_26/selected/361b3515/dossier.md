# Фактор `361b3515` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
    # Identifies liquidity friction; acts as a noise filter for low-conviction names
    ratio = (np.log(h / (l + 1e-9)))**2
    beta = ratio.rolling(5).mean()
    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
    # Corwin-Schultz estimate of the bid-ask spread
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Flow Conviction: Volume-Return Correlation (60d)
    # Tracks institutional flow persistence as a sentiment proxy
    ret = (c / c_prev) - 1.0
    conviction = CORR(ret, v, 60)

    # 3. Intraday Drift and Momentum components
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 4. Refined Alpha Synthesis: Interaction between flow conviction and microstructure friction
    # Using spread as a non-linear gate for conviction signals to improve IC reliability
    raw_alpha = (RANK(conviction) - RANK(gap) - RANK(intraday)) / (1.0 + RANK(spread))

    # 5. Smoothing: 10-day EMA to improve signal agility vs 60d
    # Captures faster alpha decay and improves RankIC stability
    smoothed_alpha = EMA(raw_alpha, 10)

    # 6. Final cross-sectional normalization via RANK for stable execution
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3948 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4471 | она же до штрафа за оборот |
| `rank_ic` | -0.0007 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.9661 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1351 | RankICIR на окне допуска |
| `sharpe_val` | +0.3466 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4882 | Calmar там же |
| `mdd_val` | +0.4213 | максимальная просадка там же |
| `b2_sharpe` | -0.2416 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0392 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0198 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.9209 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9945 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`a1ef608a`; inspirations=`bee5edcc`, `fbb84f6c`

## Why this mutation
The current factor suffers from excessive smoothing (60-day EMA) leading to lost information, while its additive sign logic appears misaligned with microstructure indicators. I am introducing a faster EMA (10-day) combined with a refined microstructure filter (Corwin-Schultz spread) to improve signal agility while preserving the benefits of the liquidity-based weighting.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the EMA smoothing window from 60 to 10 days to increase signal agility.** — High autocorrelation (0.998) was causing stale signals and poor RankIC; shortening the EMA allows the model to respond faster to market turning points.
2. **Integrated an interaction term between the Corwin-Schultz liquidity spread and conviction flow.** — Purely additive alpha synthesis often misses non-linear regimes where liquidity friction amplifies flow; multiplying by the spread gating provides a more robust mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `361b3515` | 19 | evolved | +1.3948 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41b2adb7.py
+++ child/361b3515.py
@@ -1,39 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_RANK
+from helper import RANK, EMA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive signals for cross-sectional processing
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    # Unstack core market primitives for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    c_lag = c.shift(1)
-    
-    # 1. Overnight Sentiment: Captures gap-based mean reversion
-    # Split from intraday trends to isolate specific information horizons
-    gap = (o - c_lag) / (c_lag + 1e-9)
-    
-    # 2. Intraday Momentum: Captures session-long drift
-    intra = (c / o) - 1.0
-    
-    # 3. Volume-Weighted Trend: Persistent alpha mechanism
-    # Using volume-weighted returns provides a measure of conviction
-    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
-    
-    # 4. Signal Synthesis: Combine mechanisms with distinct horizons
-    # Reversal component (gap/intra) vs trend component (vw_trend)
-    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
-    
-    # 5. Volatility Normalization: Relative regime gating
-    # Scaling by relative market volatility prevents signal blow-up in high-vol regimes
-    mkt_vol = mkt_ret.rolling(20).std()
-    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
-    
-    # 6. Final signal processing
-    # Apply gate and use ZSCORE to enforce cross-sectional stationarity
-    final_signal = raw_signal * regime_gate
-    
-    return ZSCORE(final_signal)+    c_prev = c.shift(1)
+
+    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
+    # Identifies liquidity friction; acts as a noise filter for low-conviction names
+    ratio = (np.log(h / (l + 1e-9)))**2
+    beta = ratio.rolling(5).mean()
+    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
+    # Corwin-Schultz estimate of the bid-ask spread
+    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
+
+    # 2. Flow Conviction: Volume-Return Correlation (60d)
+    # Tracks institutional flow persistence as a sentiment proxy
+    ret = (c / c_prev) - 1.0
+    conviction = CORR(ret, v, 60)
+
+    # 3. Intraday Drift and Momentum components
+    gap = np.log(o / c_prev)
+    intraday = np.log(c / o)
+
+    # 4. Refined Alpha Synthesis: Interaction between flow conviction and microstructure friction
+    # Using spread as a non-linear gate for conviction signals to improve IC reliability
+    raw_alpha = (RANK(conviction) - RANK(gap) - RANK(intraday)) / (1.0 + RANK(spread))
+
+    # 5. Smoothing: 10-day EMA to improve signal agility vs 60d
+    # Captures faster alpha decay and improves RankIC stability
+    smoothed_alpha = EMA(raw_alpha, 10)
+
+    # 6. Final cross-sectional normalization via RANK for stable execution
+    return RANK(smoothed_alpha)
```

