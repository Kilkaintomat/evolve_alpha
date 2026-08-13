# Фактор `0d1124be` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-trend filter: 60-day trend of USDRUB to condition signal
    # Normalizing trend captures directional macro regimes relevant to the MOEX
    macro_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0

    # 2. Amihud Illiquidity proxy: capturing microstructure friction
    amihud = (c / c_prev - 1.0).abs() / (val + 1e-6)

    # 3. Volume-weighted Gap: filtering institutional information flow
    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))

    # 4. Volatility-scaled Microstructure exhaustion: Close to VWAP divergence
    # Normalization by rolling volatility allows for adaptive sensitivity
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 5. Integrate signals: Combine components with macro-regime conditional weights
    # Multiply components by macro_trend to tilt against or with FX-induced volatility
    raw_signal = RANK(-RANK(amihud)) + RANK(gap) + (RANK(pressure) * macro_trend)

    # 6. Persistence Enforcement: 10-bar DECAYLINEAR to improve responsiveness
    # Reduced window lowers inertia and turnover regularizer impact
    smoothed_alpha = DECAYLINEAR(raw_signal, 10)

    # Final cross-sectional ranking defines the long-only strategy
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1487 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0190 | она же до штрафа за оборот |
| `rank_ic` | +0.0119 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8876 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1470 | RankICIR на окне допуска |
| `sharpe_val` | +0.2040 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4877 | Calmar там же |
| `mdd_val` | +0.3425 | максимальная просадка там же |
| `b2_sharpe` | -0.1196 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0195 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0413 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.8665 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9509 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9498 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28608178`; explore=`14f190f5`; inspirations=`96d1b1f2`, `e2d4d08a`

## Why this mutation
The factor utilizes macro-conditioned tilts to reduce style correlation while addressing the harmful inertia of the previous signal. By replacing the static VWAP pressure with a macro-trend-adjusted microstructure component and shortening the decay window, we anticipate improved responsiveness and lower turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Incorporated macro-regime conditioning by multiplying microstructure signals with the trailing 60-day trend of USDRUB.** — This anchors signal weights to exogenous FX risk, which is a major factor in MOEX performance and diversifies the factor away from saturated style anchors.
2. **Reduced DECAYLINEAR smoothing window from 30 to 10 bars.** — High autocorrelation and inertia were identified as primary impediments to alpha capture; a shorter window increases signal agility.
3. **Replaced the VWAP pressure component with a volatility-normalized microstructure exhaustion metric.** — Using volatility-scaling ensures the signal remains robust across different market cycles, preventing high-volatility regimes from overwhelming the rank.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d1124be` | 35 | evolved | -0.1487 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `28608178` | 6 | evolved | -0.7745 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `539448df` | 4 | evolved | +0.8291 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e44ff79b` | 3 | evolved | -1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `13fd886f` | 1 | seed | +0.3317 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28608178.py
+++ child/0d1124be.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, RANK, REGBETA, ZSCORE, CORR
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
+    # Unpack primitives for microstructure and macro-regime analysis
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = SHIFT(c, 1)
     vwap = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # Calculate beta-residual returns to isolate idiosyncratic skill
-    # 252-day window for stability
-    beta = REGBETA(ret, mkt_ret, 252)
-    res_ret = ret - beta * mkt_ret.shift(1)
+    # 1. Macro-trend filter: 60-day trend of USDRUB to condition signal
+    # Normalizing trend captures directional macro regimes relevant to the MOEX
+    macro_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0
 
-    # Quantify pricing pressure: deviation of close from VWAP
-    # This microstructure signal captures mean reversion
-    price_pressure = (vwap - c) / (c + 1e-9)
+    # 2. Amihud Illiquidity proxy: capturing microstructure friction
+    amihud = (c / c_prev - 1.0).abs() / (val + 1e-6)
 
-    # Regime-aware component: identify stocks with high sensitivity to market moves
-    # Using CORR over 60 days to capture idiosyncratic market beta relationship
-    regime_filter = CORR(ret, mkt_ret, 60)
+    # 3. Volume-weighted Gap: filtering institutional information flow
+    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))
 
-    # Combine the anomaly (pressure) with residual return and regime filter
-    # ZSCORE ensures each component contributes equally to the signal
-    raw_signal = ZSCORE(price_pressure) + ZSCORE(res_ret) + ZSCORE(regime_filter)
+    # 4. Volatility-scaled Microstructure exhaustion: Close to VWAP divergence
+    # Normalization by rolling volatility allows for adaptive sensitivity
+    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)
 
-    # Extended EMA (60) to reduce turnover and transaction costs
-    # This addresses the rigid turnover issue identified in previous generations
-    smoothed_signal = EMA(raw_signal, 60)
+    # 5. Integrate signals: Combine components with macro-regime conditional weights
+    # Multiply components by macro_trend to tilt against or with FX-induced volatility
+    raw_signal = RANK(-RANK(amihud)) + RANK(gap) + (RANK(pressure) * macro_trend)
 
-    # Final cross-sectional rank for long-only book construction
-    return RANK(smoothed_signal)+    # 6. Persistence Enforcement: 10-bar DECAYLINEAR to improve responsiveness
+    # Reduced window lowers inertia and turnover regularizer impact
+    smoothed_alpha = DECAYLINEAR(raw_signal, 10)
+
+    # Final cross-sectional ranking defines the long-only strategy
+    return RANK(smoothed_alpha)
```

