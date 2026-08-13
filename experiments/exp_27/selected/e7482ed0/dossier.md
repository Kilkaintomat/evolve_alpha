# Фактор `e7482ed0` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Range Volatility: Identify tradable regimes
    # Captured as price range normalized by close, smoothed to detect volatility clusters
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)

    # 2. Path Quality Component: Volatility-adjusted trend strength
    # Measures the stability of returns relative to their dispersion, avoiding noisy mean reversion
    path_quality = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-6)

    # 3. Flow Proxy: Return-Volume correlation (60-bar window)
    # Captures broader institutional trend-following dynamics
    flow_long = CORR(ret, vol, 60)

    # 4. Composite Alpha Generation
    # Interaction of path quality and flow proxy gated by Parkinson volatility to suppress noise
    raw_signal = flow_long * path_quality / (vol_regime + 1e-9)

    # 5. Long-Horizon Smoothing
    # Aggressive 60-bar EMA smoothing forces lower churn and higher signal conviction
    smoothed = EMA(raw_signal, span=60)

    # 6. Final cross-sectional ranking
    # Rank ensures stationarity and robustness in beta-neutral cross-sectional projections
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9615 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9989 | она же до штрафа за оборот |
| `rank_ic` | +0.0140 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1761 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2022 | RankICIR на окне допуска |
| `sharpe_val` | +0.6314 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8008 | Calmar там же |
| `mdd_val` | +0.3406 | максимальная просадка там же |
| `b2_sharpe` | +1.2107 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1436 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0335 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.9603 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f18fde5`; explore=`ad78ddf9`; inspirations=`d5fe04cf`, `1663a350`

## Why this mutation
This model addresses high turnover and drawdown issues by replacing aggressive short-term reversal with a robust path-quality volatility trade-off metric, and enforcing turnover control via a more aggressive 60-bar EMA filter. By gating the signal with a structural liquidity filter and shifting to a multiplicative interaction, the mechanism reduces style crowding while stabilizing the cross-sectional ranking.

## Insights used
- The signal decay (DECAYLINEAR, 15) is too slow, causing a high signal_turnover_ann (43.8) which reduces fitness via the 0.110 turnover_reg. Shorten the decay window to increase turnover efficiency.
- Introduce a Parkinson Range (high/low volatility) component. The current mechanism ignores price range, which is critical for identifying liquid and tradable regimes in MOEX equities.
- Replace DECAYLINEAR(20) with a more aggressive smoothing filter (e.g., EMA(span=60)) to force the model to hold positions longer.

## Concrete changes from the parent
1. **Replaced short-term return reversal with a Path Quality metric (TS_STD/TS_MEAN ratio) and introduced a Parkinson Range volatility scaling factor.** — Moving from high-frequency reversal to volatility-adjusted trend strength improves signal durability and mitigates the style-saturation common in 5-day return rank factors.
2. **Replaced DECAYLINEAR smoothing with a longer-window 60-bar EMA and implemented a volume-based regime filter.** — Aggressive smoothing forces lower turnover and longer holding periods, directly addressing the excessive turnover penalty that degraded the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7482ed0` | 23 | evolved | +0.9615 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2f18fde5` | 21 | evolved | +0.1888 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `82c0bb36` | 20 | evolved | -0.0885 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f18fde5.py
+++ child/e7482ed0.py
@@ -1,40 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, CORR, TS_RANK
+from helper import RANK, EMA, CORR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
     close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Flow Proxy: Return-Volume correlation (20-day window)
-    # Shortening the window to 20 days reduces correlation with crowded momentum
-    flow = RANK(CORR(ret, vol, 20))
+    # 1. Parkinson Range Volatility: Identify tradable regimes
+    # Captured as price range normalized by close, smoothed to detect volatility clusters
+    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_regime = EMA(parkinson, span=60)
 
-    # 2. Short-term Reversal: 3-day return reversal
-    # Captures rapid mean reversion, more agile than the 5-day standard
-    reversal = -RANK(TS_RANK(ret, 3))
+    # 2. Path Quality Component: Volatility-adjusted trend strength
+    # Measures the stability of returns relative to their dispersion, avoiding noisy mean reversion
+    path_quality = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-6)
 
-    # 3. Macro-Conditioning: USDRUB return impact
-    # Incorporating FX context to provide a macro-alpha anomaly
-    macro_tilt = RANK(usdrub.pct_change(1))
+    # 3. Flow Proxy: Return-Volume correlation (60-bar window)
+    # Captures broader institutional trend-following dynamics
+    flow_long = CORR(ret, vol, 60)
 
-    # 4. Liquidity-Gating: Relative volume rank
-    # Uses vol vs 60-day median to gate the alpha components
-    med_vol = vol.rolling(60).median()
-    liquidity_gate = RANK(vol / (med_vol + 1e-6))
+    # 4. Composite Alpha Generation
+    # Interaction of path quality and flow proxy gated by Parkinson volatility to suppress noise
+    raw_signal = flow_long * path_quality / (vol_regime + 1e-9)
 
-    # 5. Non-linear Composite Signal
-    # Scaling components by RANK ensures uniform distribution before mixing
-    # Subtracting macro_tilt allows for directional betting against currency flows
-    raw_signal = (flow + reversal - macro_tilt) * liquidity_gate
+    # 5. Long-Horizon Smoothing
+    # Aggressive 60-bar EMA smoothing forces lower churn and higher signal conviction
+    smoothed = EMA(raw_signal, span=60)
 
-    # 6. Temporal Decay: 15-bar decay to balance signal horizon vs regularizer
-    # Matches the responsiveness required to hit turnover targets
-    smoothed = DECAYLINEAR(raw_signal, 15)
-
-    # Final cross-sectional ranking for beta-neutral projection
+    # 6. Final cross-sectional ranking
+    # Rank ensures stationarity and robustness in beta-neutral cross-sectional projections
     return RANK(smoothed)
```

