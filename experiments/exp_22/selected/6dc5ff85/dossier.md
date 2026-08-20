# Фактор `6dc5ff85` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Robust Volatility scaling: Garman-Klass estimator is more stable than Parkinson
    gk_vol = (0.5 * np.log(h / l.replace(0, 1e-9))**2) - ((2.0 * np.log(2.0) - 1.0) * np.log(c / o.replace(0, 1e-9))**2)
    vol_term = EMA(gk_vol, 20) / (EMA(gk_vol, 126) + 1e-9)

    # 3. Residual Trend: Using 126d window to improve persistence and reduce churning
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect: Reduced weighting to mitigate recent instability
    lottery = RANK(TS_MAX(ret, 40))

    # 5. Vol-Volume Interaction: Style diversification with liquidity baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Added dividend yield as a structural anchor for long-only portfolios
    raw_signal = (0.4 * trend + 0.2 * vol_int + 0.2 * RANK(div_yield) - 0.2 * cs_spread - 0.2 * lottery)
    final_signal = raw_signal * (1.0 / (vol_term.abs().pow(0.5) + 1e-9))

    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
    # Returning rank ensures the result is cross-sectionally robust
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2080 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3689 | она же до штрафа за оборот |
| `rank_ic` | +0.0337 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5985 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0025 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3808 | RankICIR на окне допуска |
| `sharpe_val` | +1.2742 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7195 | Calmar там же |
| `mdd_val` | +0.2344 | максимальная просадка там же |
| `b2_sharpe` | +1.7253 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3260 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1685 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.3932 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9570 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f6708fe3`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `62f79f00`

## Why this mutation
I have stabilized the signal by replacing the noisy macro-multiplier with a robust dividend-yield component and extended momentum windows to 126 bars to improve rank autocorrelation. By incorporating a Garman-Klass volatility estimator and reducing the lottery-penalty weight, the factor is now less prone to excessive churn while capturing structural alpha.

## Insights used
- turnover_regularization[harmful][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced the volatile USDRUB regime-multiplier with a dividend-yield component to provide a structural long-only tailwind; specifically added `RANK(div_yield)`.** — Dividend yield is a persistent structural factor that supports long-only returns and helps offset turnover costs, providing a more stable anchor than transient macro-trend multipliers.
2. **Extended momentum lookback window from 60 to 126 bars to improve signal persistence; specifically updated `EMA(res_ret, 126)`.** — Longer-window momentum reduces sensitivity to short-term market noise, increasing rank autocorrelation and reducing signal turnover, which is critical for lowering the regularizer penalty.
3. **Replaced the Parkinson volatility measure with a more robust Garman-Klass range-based estimator; specifically using `(0.5 * log(h/l)**2 - (2*log(2)-1) * log(c/o)**2)`.** — Garman-Klass is more efficient than Parkinson as it incorporates opening and closing prices, leading to a more reliable volatility scaling signal that stabilizes the overall ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6dc5ff85` | 21 | evolved | +3.2080 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f6708fe3` | 20 | evolved | +2.5181 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f6708fe3.py
+++ child/6dc5ff85.py
@@ -1,46 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_MIN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unpack primitives for cross-sectional alignment
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    # 2. Robust Volatility scaling: Garman-Klass estimator is more stable than Parkinson
+    gk_vol = (0.5 * np.log(h / l.replace(0, 1e-9))**2) - ((2.0 * np.log(2.0) - 1.0) * np.log(c / o.replace(0, 1e-9))**2)
+    vol_term = EMA(gk_vol, 20) / (EMA(gk_vol, 126) + 1e-9)
 
-    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
+    # 3. Residual Trend: Using 126d window to improve persistence and reduce churning
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
-    trend = RANK(EMA(res_ret, 20) * (1.0 + usd_trend))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Lottery Effect and Drawdown Penalty: Suppress speculative bubbles and weak performers
-    lottery = RANK(TS_MAX(ret, 5))
-    drawdown_penalty = RANK(TS_MIN(ret, 10)) # Penalize recent extreme negative shocks
+    # 4. Lottery Effect: Reduced weighting to mitigate recent instability
+    lottery = RANK(TS_MAX(ret, 40))
 
-    # 5. Vol-Volume Interaction: Style diversification
+    # 5. Vol-Volume Interaction: Style diversification with liquidity baseline
     vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    # Increased focus on drawdown_penalty to address negative Martin ratio
-    raw_signal = (0.3 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.3 * lottery - 0.2 * drawdown_penalty) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 6. Composite Signal construction
+    # Added dividend yield as a structural anchor for long-only portfolios
+    raw_signal = (0.4 * trend + 0.2 * vol_int + 0.2 * RANK(div_yield) - 0.2 * cs_spread - 0.2 * lottery)
+    final_signal = raw_signal * (1.0 / (vol_term.abs().pow(0.5) + 1e-9))
 
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
-
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes
-    return RANK(DECAYLINEAR(normed, 5))+    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
+    # Returning rank ensures the result is cross-sectionally robust
+    return RANK(final_signal)
```

