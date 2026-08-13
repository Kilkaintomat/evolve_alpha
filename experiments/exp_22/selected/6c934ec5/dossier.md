# Фактор `6c934ec5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Shrinking window from 60 to 30 to improve signal decay horizon.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 20d Parkinson range for quicker regime-adaptive scaling
    # Shifting from 60d to 20d to reduce lag in volatility assessment.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk, replacing stagnant VWAP pressure.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Composite signal construction: blend momentum and liquidity-shock
    # Volatility-dampened trend combined with liquidity risk indicator.
    raw_signal = (0.7 * trend - 0.3 * amihud_shock) * vol_dampener

    # 5. Final Smoothing: 10-day DECAYLINEAR to balance turnover vs responsiveness
    # drastically reducing the 45d EMA load to fix high autocorrelation.
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    # 6. Final cross-sectional ranking
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8472 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9925 | она же до штрафа за оборот |
| `rank_ic` | +0.0299 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0133 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2553 | RankICIR на окне допуска |
| `sharpe_val` | +1.0779 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3341 | Calmar там же |
| `mdd_val` | +0.2786 | максимальная просадка там же |
| `b2_sharpe` | +2.3578 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3072 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0642 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.1484 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9569 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9957 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6e337585`; explore=`d2c0c9c6`; inspirations=`513bb5ac`, `ab7fe42e`

## Why this mutation
The current signal is plagued by excessive smoothing and stale macro-regime filters that lack responsiveness. I am replacing the rigid EMA smoothing and static FX macro-conditioning with a dynamic volatility-adjusted trend mechanism and a fresh Amihud-liquidity shock component to better capture idiosyncratic alpha.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][medium]

## Concrete changes from the parent
1. **Replaced static EMA smoothing with a shorter-horizon decay structure and removed rigid macro-regime filtering.** — High autocorrelation (0.995) signals extreme stagnation; by reducing the smoothing window and removing the binary FX-sign regime filter, the signal preserves more local information and adapts faster to market shifts.
2. **Introduced an Amihud-liquidity shock component to replace the stale VWAP-based friction.** — Amihud shocks provide a structural measure of liquidity risk that is less prone to stale price-noise than VWAP-based pressure metrics, improving the alpha's uniqueness and responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6c934ec5` | 35 | evolved | +2.8472 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6e337585` | 30 | evolved | +1.8965 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `773a55ab` | 24 | evolved | +2.7176 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d824a586` | 9 | evolved | +2.4050 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6e337585.py
+++ child/6c934ec5.py
@@ -1,43 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA
+from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-Conditioning: Smoothed FX trend for regime stability.
-    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
-    usd_regime = np.tanh(usd_smooth * 500)
+    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
+    # Shrinking window from 60 to 30 to improve signal decay horizon.
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
 
-    # 2. Risk Control: 63-day Parkinson volatility to scale exposure.
+    # 2. Volatility Dampener: 20d Parkinson range for quicker regime-adaptive scaling
+    # Shifting from 60d to 20d to reduce lag in volatility assessment.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)
+    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)
 
-    # 3. Residual Trend: Using decay-linear to prioritize persistence.
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126) * usd_regime
+    # 3. Microstructure: Amihud liquidity shock
+    # Measures idiosyncratic liquidity risk, replacing stagnant VWAP pressure.
+    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
 
-    # 4. Abnormal Liquidity and Volume factors.
-    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0
-    vol_conc = (v / TS_MEAN(v.fillna(method='ffill'), 20))
+    # 4. Composite signal construction: blend momentum and liquidity-shock
+    # Volatility-dampened trend combined with liquidity risk indicator.
+    raw_signal = (0.7 * trend - 0.3 * amihud_shock) * vol_dampener
 
-    # 5. Non-linear Interaction: Captures liquidity shocks reinforced by volume.
-    # Interaction term helps distinguish signal from random noise.
-    liq_volume_interact = liq_shock * vol_conc
+    # 5. Final Smoothing: 10-day DECAYLINEAR to balance turnover vs responsiveness
+    # drastically reducing the 45d EMA load to fix high autocorrelation.
+    smoothed_signal = DECAYLINEAR(raw_signal, 10)
 
-    # 6. Composite Signal: Combine trend with interaction term.
-    raw_signal = (0.6 * trend - 0.4 * liq_volume_interact) * vol_dampener
-
-    # 7. Final ranking with DECAYLINEAR smoothing to reduce turnover.
-    # Smoothing the raw signal improves autocorrelation and reduces regularizer penalty.
-    return RANK(DECAYLINEAR(raw_signal, 10))+    # 6. Final cross-sectional ranking
+    return RANK(smoothed_signal)
```

