# Фактор `9c560247` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Extended 252d EMA for signal persistence and reduced drift
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # 252d normalization dampens volatile regime shifts
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. VWAP Deviation as institutional pressure proxy
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Continuous Trend Strength replaces binary abs_mom filter
    # Smoother transition reduces rank volatility and turnover
    trend_strength = RANK(EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9))

    # 6. Liquidity-Beta interaction
    # Captures liquidity risk premium sensitive to market return correlation
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 7. Composite Signal construction
    # Weighted to prioritize momentum stability and liquidity risk
    raw_signal = (0.3 * trend + 0.2 * trend_strength - 0.2 * cs_spread - 0.2 * vwap_dev + 0.1 * liq_beta)
    
    # Final scaling to prevent outlier dominance and maintain volatility consistency
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4244 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6738 | она же до штрафа за оборот |
| `rank_ic` | +0.0367 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1615 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3563 | RankICIR на окне допуска |
| `sharpe_val` | +1.2251 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6893 | Calmar там же |
| `mdd_val` | +0.2422 | максимальная просадка там же |
| `b2_sharpe` | +2.5826 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4452 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1109 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.7786 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8818 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`cf1fd631`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `d9f9c6ef`

## Why this mutation
I am combining the structural robustness of the VWAP-momentum approach with a diversified liquidity-beta factor to address the identified turnover and recency issues. Specifically, I'm replacing the binary abs_mom filter with a continuous signal-to-noise ratio to improve ranking stability and recency consistency.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_tuning

## Concrete changes from the parent
1. **Replaced the binary absolute momentum filter with a continuous trend-strength metric.** — Binary filters create sharp regime jumps that cause high turnover. A continuous metric (EMA(ret, 252) / TS_STD(ret, 252)) provides a smooth signal that stabilizes the ranking.
2. **Introduced a liquidity-beta interaction factor: CORR(ret, mkt_ret, 60) * turnover_ratio.** — This captures the liquidity risk premium by scaling market sensitivity with trading volume, which was missing in the previous iteration and helps differentiate the alpha signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c560247` | 26 | evolved | +3.4244 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf1fd631` | 25 | evolved | +3.7322 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `742f8149` | 22 | evolved | +3.6260 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf1fd631.py
+++ child/9c560247.py
@@ -1,40 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz friction (252d for stability)
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Extended 252d EMA for signal persistence and reduced drift
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 252))
 
-    # 2. Dynamic Volatility: Parkinson range scaling (126/252 ratio)
+    # 2. Dynamic Volatility: Parkinson range stability
+    # 252d normalization dampens volatile regime shifts
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)
+    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum (126d window for faster response)
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window
     beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Mechanism Expansion: Overnight gap captures idiosyncratic intraday open drift
-    gap = RANK(o / c.shift(1) - 1.0)
+    # 4. VWAP Deviation as institutional pressure proxy
+    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)
 
-    # 5. Macro-Tilt: USDRUB trend to capture regime shifts in ruble-denominated assets
-    usd_delta = RANK(usdrub / usdrub.shift(20) - 1.0)
+    # 5. Continuous Trend Strength replaces binary abs_mom filter
+    # Smoother transition reduces rank volatility and turnover
+    trend_strength = RANK(EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9))
 
-    # 6. Composite Signal: Balancing momentum, friction, and macro-idiosyncrasies
-    # Weights selected to emphasize trend and macro signals over friction
-    raw_signal = (0.4 * trend + 0.3 * usd_delta + 0.2 * gap - 0.1 * cs_spread) / (vol_term.pow(0.2) + 1e-9)
+    # 6. Liquidity-Beta interaction
+    # Captures liquidity risk premium sensitive to market return correlation
+    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)
 
-    # 7. Final ranking with DECAYLINEAR to smooth signal and reduce churn
-    return RANK(DECAYLINEAR(raw_signal, 20))+    # 7. Composite Signal construction
+    # Weighted to prioritize momentum stability and liquidity risk
+    raw_signal = (0.3 * trend + 0.2 * trend_strength - 0.2 * cs_spread - 0.2 * vwap_dev + 0.1 * liq_beta)
+    
+    # Final scaling to prevent outlier dominance and maintain volatility consistency
+    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
+
+    # Final cross-sectional ranking
+    return RANK(final_signal)
```

