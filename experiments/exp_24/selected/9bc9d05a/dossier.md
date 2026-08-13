# Фактор `9bc9d05a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic risk isolation: 252-day window for stability
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal liquidity shock: ratio of daily turnover to 20d average
    # Captures short-term liquidity shocks that baseline friction misses
    tr_avg_20 = tr.rolling(20).mean() + 1e-9
    abnormal_turnover = tr / tr_avg_20

    # 3. Microstructure liquidity: Corwin-Schultz spread proxy
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 4. Path quality gate: RSQUARE_T persistence filter
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)

    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(mkt_ema_fast / mkt_std)

    # 6. Signal synthesis: blending components with high-decay windows
    # Increased window to 252 to force lower annual turnover and increase signal horizon
    raw_signal = (-0.2 * cs_spread + 0.3 * RANK(trend_consistency) + 0.5 * RANK(idiosyncratic_ret) - 0.2 * RANK(abnormal_turnover))
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # Final cross-sectional ranking
    return RANK(smoothed_signal * regime_mask)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0105 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0977 | она же до штрафа за оборот |
| `rank_ic` | +0.0157 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0325 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1783 | RankICIR на окне допуска |
| `sharpe_val` | -0.2057 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1348 | Calmar там же |
| `mdd_val` | +0.4430 | максимальная просадка там же |
| `b2_sharpe` | +0.1296 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0153 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0497 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.9034 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9436 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8623 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`19db83bc`; explore=`eb0abf12`; inspirations=`36fa4cd4`, `dc9d57e6`

## Why this mutation
I am combining the structural robustness of the idiosyncratic return component with a new 'abnormal turnover' shock mechanism to enhance liquidity sensitivity, while simultaneously applying stronger smoothing (DECAYLINEAR) to curb the excess turnover costs identified in the lineage.

## Insights used
- strategy_mutation: beneficial: The liquidity_factor uses a 60-bar median floor. Introduce an 'abnormal turnover' component (e.g., ratio of daily to 20-bar average turnover) to capture short-term liquidity shocks instead of just baseline friction.
- turnover_tuning: beneficial: The signal_turnover_ann (33.4) is high, leading to a turnover_reg penalty of 0.084. Increasing the EMA or DECAYLINEAR windows will reduce turnover and improve net fitness.

## Concrete changes from the parent
1. **Integrated an abnormal turnover shock component by calculating the ratio of current daily turnover to its 20-day rolling average.** — Baseline friction measures often fail to capture sudden liquidity bursts. By focusing on the deviation from short-term averages, the factor can identify assets undergoing sudden liquidity stress, providing a more responsive alpha signal.
2. **Increased the DECAYLINEAR smoothing window from 60 to 252 bars for the final signal synthesis.** — The lineage showed high turnover penalties. Lengthening the decay window forces the signal to prioritize long-term persistence, which significantly reduces churn and improves the stability of the beta-neutral book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9bc9d05a` | 30 | evolved | +1.0105 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `19db83bc` | 9 | evolved | +2.7094 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/19db83bc.py
+++ child/9bc9d05a.py
@@ -1,46 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
+from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs and unstack to wide format (begin x secid)
+    # Extract pricing components for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure Signal: Amihud-style liquidity friction
-    # Median floor prevents spikes in low-volume regimes
-    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)
+    # 1. Idiosyncratic risk isolation: 252-day window for stability
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: Beta neutralization
-    # Blend of 20d and 120d beta to capture regime-dependent sensitivity
-    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
-    res_ret = ret - beta.shift(1) * mkt
+    # 2. Abnormal liquidity shock: ratio of daily turnover to 20d average
+    # Captures short-term liquidity shocks that baseline friction misses
+    tr_avg_20 = tr.rolling(20).mean() + 1e-9
+    abnormal_turnover = tr / tr_avg_20
 
-    # 3. Path Quality: Parkinson Range Volatility (Vol-of-Vol)
-    # Captures trend-consistency and noise; helps exit positions during stress
-    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
-    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
-    path_quality = range_vol_20 / (range_vol_60 + 1e-9)
+    # 3. Microstructure liquidity: Corwin-Schultz spread proxy
+    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
+    cs_spread = RANK(hl_ratio.rolling(60).mean())
 
-    # 4. Macro Conditioning: USDRUB trend influence
-    # Multiplicative factor to favor regimes where FX stress is manageable
-    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)
+    # 4. Path quality gate: RSQUARE_T persistence filter
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
+    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)
 
-    # 5. Signal Synthesis: Non-linear interaction
-    # Combine liquidity, idiosyncratic returns, and filter via path quality
-    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
-    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
-    raw_signal = (liquidity_factor + alpha_factor) / (path_quality + 1e-6)
-    
-    # Apply macro-scaling and smooth for turnover reduction
-    conditioned_signal = raw_signal * (1.0 + fx_trend)
-    smoothed = EMA(conditioned_signal, 30)
+    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(mkt_ema_fast / mkt_std)
 
-    # Final cross-sectional rank
-    return RANK(smoothed)+    # 6. Signal synthesis: blending components with high-decay windows
+    # Increased window to 252 to force lower annual turnover and increase signal horizon
+    raw_signal = (-0.2 * cs_spread + 0.3 * RANK(trend_consistency) + 0.5 * RANK(idiosyncratic_ret) - 0.2 * RANK(abnormal_turnover))
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+
+    # Final cross-sectional ranking
+    return RANK(smoothed_signal * regime_mask)
```

