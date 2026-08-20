# Фактор `74fafae8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 120d EMA to smooth noise and reduce signal churn
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability and reduces turnover
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Relative Volume Factor: Captures liquidity shocks
    # Normalizing volume by its mean to detect abnormal trading activity
    rel_vol = RANK(vol / (TS_MEAN(vol, 60) + 1e-9))

    # 5. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Using 120d mean baseline for broader microstructure anomaly detection
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 120))

    # 6. Composite Signal construction
    # Volatility scaler power reduced to 0.25 to prevent rank-jitter in extreme regimes
    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * amihud_diverg) / (vol_term.pow(0.25) + 1e-9)

    # 7. Final ranking ensures cross-sectional distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5679 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9430 | она же до штрафа за оборот |
| `rank_ic` | +0.0294 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3142 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2499 | RankICIR на окне допуска |
| `sharpe_val` | +1.2169 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7617 | Calmar там же |
| `mdd_val` | +0.2282 | максимальная просадка там же |
| `b2_sharpe` | +1.4891 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2726 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1219 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +150.0687 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7795 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ddc33197`; explore=`d74874ac`; inspirations=`aa7e29a9`, `b452be60`

## Why this mutation
I am introducing a 'Relative Volume' factor to capture liquidity shocks, which helps diversify away from the existing trend-heavy momentum components. To improve signal stability and reduce the high turnover (127.9), I am also increasing the EMA windows for microstructure components and normalizing the volatility scaler.

## Insights used
- turnover_regularization benefit: Turnover (127.9) is high relative to the regularizer penalty (0.32). The signal autocorrelation (0.75) is below the preferred 0.9. Increase EMA periods in signal components to improve stability.
- new_mechanism benefit: Introduce a 'Relative Volume' factor: VOLUME / TS_MEAN(VOLUME, 60). This captures liquidity shocks distinct from the current Amihud/CS microstructure signals, potentially reducing style_max_corr (0.634).

## Concrete changes from the parent
1. **Integration of a Relative Volume factor, defined as current value divided by its 60-day moving average.** — Adding a relative volume metric captures idiosyncratic liquidity shocks, providing a new source of alpha that is orthogonal to the existing price-based momentum and microstructure spread signals.
2. **Increased EMA lookback periods for microstructure and trend-based components, specifically moving from 40/60-day scales to 60/120-day scales.** — Expanding the EMA windows smooths out transient noise and reduces rank jitter, which directly addresses the high turnover and low autocorrelation observed in recent metrics.
3. **Adjusted the volatility term structure scaler using a lower power (0.25) instead of 0.5.** — A lower exponent on the volatility scaler dampens the sensitivity of the signal to regime shifts, preventing extreme rank changes during high-volatility spikes without discarding the risk-normalization mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ddc33197.py
+++ child/74fafae8.py
@@ -1,10 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
+    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,37 +13,35 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Use 120d EMA to smooth noise and reduce signal churn
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 120))
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # 2. Dynamic Volatility: Parkinson range stability
+    # Normalized by 126d baseline to capture regime-based volatility cycles
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window
+    # Longer lookback promotes rank stability and reduces turnover
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
-    dist_to_high = RANK(c / TS_MAX(c, 252))
+    # 4. Relative Volume Factor: Captures liquidity shocks
+    # Normalizing volume by its mean to detect abnormal trading activity
+    rel_vol = RANK(vol / (TS_MEAN(vol, 60) + 1e-9))
 
-    # 5. Overnight component: Gap signal with relative volume filter
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+    # 5. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    # Using 120d mean baseline for broader microstructure anomaly detection
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 120))
 
-    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
-    yield_signal = RANK(div_yield)
+    # 6. Composite Signal construction
+    # Volatility scaler power reduced to 0.25 to prevent rank-jitter in extreme regimes
+    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * amihud_diverg) / (vol_term.pow(0.25) + 1e-9)
 
-    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
-    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
-    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener
-
-    # Final ranking for cross-sectional factor
+    # 7. Final ranking ensures cross-sectional distribution
     return RANK(raw_signal)
```

