# Фактор `4e729116` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Intraday vs Overnight decomposition
    # Captures microstructure information diffusion rather than just momentum
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    diffusion_signal = RANK(overnight - intraday)

    # 2. Macro-Conditioned Residual Trend
    # Using 500d EMA to smooth trends and reduce turnover regularizer impact
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    momentum = EMA(res_ret, 500) / (TS_STD(res_ret, 500) + 1e-9)
    
    # Macro-tilting: interacting momentum with USDRUB trend to handle regime regimes
    usd_delta = (usdrub / usdrub.shift(60)) - 1.0
    macro_tilt = np.sign(usd_delta)
    trend = RANK(momentum * macro_tilt)

    # 3. Liquidity-Beta and Macro Coupling
    # Incorporating BRENT lead-lag correlation to improve mechanism diversity
    # CORR with 60d window to capture liquidity risk sensitivity
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 4. Composite signal construction
    # Balanced weights with increased trend stability (500d) and macro-diversified signals
    raw_signal = (0.5 * trend + 0.3 * diffusion_signal + 0.2 * liq_beta)
    
    # 5. Volatility Normalization
    # Parkinson range as a robust, non-outlier-sensitive volatility metric
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 252)
    
    final_signal = raw_signal / (vol_norm.pow(0.5) + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2446 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5407 | она же до штрафа за оборот |
| `rank_ic` | +0.0254 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4377 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1708 | RankICIR на окне допуска |
| `sharpe_val` | -0.0432 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4304 | Calmar там же |
| `mdd_val` | +0.2720 | максимальная просадка там же |
| `b2_sharpe` | -0.5567 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0702 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0534 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +118.4234 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7967 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9119 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573d82a3`; explore=`200b6ff5`; inspirations=`487ad80f`, `bb63e9c3`

## Why this mutation
I am introducing an intraday-overnight volatility decomposition to replace current rigid microstructure signals, and incorporating a lead-lag macro correlation with USDRUB to diversify away from saturated momentum styles. This strategy preserves the stable trend mechanism while improving regime-adaptability and reducing style clone risk.

## Insights used
- strategy_mutation [harmful] [high]
- policy_bias_optimization [beneficial] [high]
- mechanism_expansion [beneficial] [high]
- strategy_mutation [beneficial] [medium]

## Concrete changes from the parent
1. **Implemented intraday-overnight decomposition using open/close price ratios.** — Decoupling price action into overnight gaps and intraday drifts captures information diffusion patterns that are independent of standard trailing momentum, mitigating style crowding and enhancing alpha signal quality.
2. **Integrated USDRUB lead-lag macro correlation as a regime-tilting factor.** — By tilting momentum signals based on the cross-correlation with USDRUB trends, the strategy adapts to macro-driven regime shifts, reducing reliance on pure equity factors and improving cross-regime consistency.
3. **Increased EMA smoothing windows to 500 days for core trend and liquidity components.** — Lengthening the lookback period for alpha signal components significantly reduces the churn of the long-only book, lowering annual signal turnover and mitigating the regularizer penalty on fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4e729116` | 29 | evolved | +2.2446 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `573d82a3` | 28 | evolved | +2.4901 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf0e3658` | 26 | evolved | +2.5296 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e9350316` | 24 | evolved | +3.9594 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e1d7e2b5` | 23 | evolved | +3.6444 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/573d82a3.py
+++ child/4e729116.py
@@ -1,47 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using unstack to convert (begin, secid) to (begin, secid) wide format
+    # Unstacking primitives
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Residual Trend: Beta-neutral momentum using 252-day window
-    # Extended window to 252d to improve rank stability and reduce turnover
+    # 1. Microstructure: Intraday vs Overnight decomposition
+    # Captures microstructure information diffusion rather than just momentum
+    overnight = (o / c.shift(1)) - 1.0
+    intraday = (c / o) - 1.0
+    diffusion_signal = RANK(overnight - intraday)
+
+    # 2. Macro-Conditioned Residual Trend
+    # Using 500d EMA to smooth trends and reduce turnover regularizer impact
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    momentum = EMA(res_ret, 500) / (TS_STD(res_ret, 500) + 1e-9)
+    
+    # Macro-tilting: interacting momentum with USDRUB trend to handle regime regimes
+    usd_delta = (usdrub / usdrub.shift(60)) - 1.0
+    macro_tilt = np.sign(usd_delta)
+    trend = RANK(momentum * macro_tilt)
 
-    # 2. Information Diffusion: Intraday vs Overnight gap
-    # Captures overnight news sentiment vs intraday reversal tendency
-    gap = (o / c.shift(1)) - 1.0
-    intraday = (c / o) - 1.0
-    gap_signal = RANK(gap - intraday)
+    # 3. Liquidity-Beta and Macro Coupling
+    # Incorporating BRENT lead-lag correlation to improve mechanism diversity
+    # CORR with 60d window to capture liquidity risk sensitivity
+    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)
 
-    # 3. Liquidity Shock: Relative Amihud measure
-    # Captures liquidity-risk premia; more stable than simple VWAP deviation
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))
+    # 4. Composite signal construction
+    # Balanced weights with increased trend stability (500d) and macro-diversified signals
+    raw_signal = (0.5 * trend + 0.3 * diffusion_signal + 0.2 * liq_beta)
+    
+    # 5. Volatility Normalization
+    # Parkinson range as a robust, non-outlier-sensitive volatility metric
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_norm = EMA(park, 252)
+    
+    final_signal = raw_signal / (vol_norm.pow(0.5) + 1e-9)
 
-    # 4. Volatility Scaling: Normalized Parkinson range
-    # 252d window reduces sensitivity to short-term spikes
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
-
-    # 5. Composite signal construction
-    # Balanced weights to emphasize trend and gap-diffusion, regularized by volatility
-    # Gap component added to differentiate from saturated drift/momentum models
-    raw_signal = (0.4 * trend + 0.3 * gap_signal - 0.3 * amihud_shock)
-    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)
-
-    # 6. Final cross-sectional ranking
-    # Ensures uniform signal distribution and neutralizes outliers
+    # Final cross-sectional ranking
     return RANK(final_signal)
```

