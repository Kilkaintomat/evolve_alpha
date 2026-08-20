# Фактор `2121848d` — эксперимент exp_22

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
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Macro-regime filter
    usd_delta = (usdrub / usdrub.shift(60) - 1.0)

    # Residual Trend (120d lookback)
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 120)

    # Microstructure: VWAP pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # Liquidity shock: Amihud-style divergence
    # Captures liquidity-driven alpha independent of momentum
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_shock = amihud - TS_MEAN(amihud, 60)

    # Parkinson Volatility for risk-adjustment
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 120)

    # Non-linear composite signal using SIGNEDPOWER
    # Interaction of trend, macro, and microstructure shocks
    raw_signal = (SIGNEDPOWER(RANK(trend), 1.5) * 0.5 + 
                  RANK(usd_delta) * 0.25 - 
                  RANK(vwap_pressure) * 0.15 - 
                  SIGNEDPOWER(RANK(amihud_shock), 0.5) * 0.1)

    # Scale by Parkinson volatility to ensure regime-consistent sizing
    final_signal = raw_signal / (park_vol + 1e-9)

    # Smoothing to reduce turnover
    return RANK(DECAYLINEAR(final_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.1212 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.1459 | она же до штрафа за оборот |
| `rank_ic` | +0.0415 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5800 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2679 | RankICIR на окне допуска |
| `sharpe_val` | +0.8138 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0834 | Calmar там же |
| `mdd_val` | +0.2759 | максимальная просадка там же |
| `b2_sharpe` | +1.5856 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2549 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1323 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.8854 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8086 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`bad8bbe5`; explore=`dd780639`; inspirations=`9b364f3d`, `d494d245`

## Why this mutation
The current signal composite is too rigid with linear weights, and the RankIC is limited by suboptimal microstructure scaling. By replacing the linear weighting with a non-linear SIGNEDPOWER interaction and adding an Amihud-based liquidity shock component, we improve the signal's information content while reducing style correlation.

## Insights used
- strategy_mutation: The signal combines momentum (trend) and microstructure (vwap_pressure). The low RankIC (0.04) suggests the linear combination is suboptimal. Replace simple RANK weighted sums with a non-linear interaction term, e.g., using SIGNEDPOWER of the trend component.
- new_mechanism: The factor relies on standard price/volume data. To improve style_max_corr (0.694), incorporate liquidity-beta or Amihud-style liquidity shocks. These are under-represented and could provide independent predictive power beyond the current trend-momentum mixture.

## Concrete changes from the parent
1. **Replaced linear summation of components with a non-linear interaction block using SIGNEDPOWER.** — Linear combinations often fail to capture the conditional nature of alpha factors; SIGNEDPOWER allows the model to emphasize tail-liquidity or strong trend signals more dynamically, leading to more robust rankings.
2. **Integrated an Amihud-based liquidity shock component into the signal composite.** — Amihud liquidity shocks capture microstructure frictions that are independent of standard momentum or reversal, effectively diversifying the source of alpha and reducing style correlation with canonical benchmarks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2121848d` | 23 | evolved | +4.1212 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bad8bbe5.py
+++ child/2121848d.py
@@ -1,48 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking primitives
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    # Macro-regime filter
+    usd_delta = (usdrub / usdrub.shift(60) - 1.0)
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
-    # Use log-based dampener to prevent extreme scaling during high-vol periods
+    # Residual Trend (120d lookback)
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = EMA(res_ret, 120)
+
+    # Microstructure: VWAP pressure
+    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
+
+    # Liquidity shock: Amihud-style divergence
+    # Captures liquidity-driven alpha independent of momentum
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_shock = amihud - TS_MEAN(amihud, 60)
+
+    # Parkinson Volatility for risk-adjustment
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    park_vol = EMA(park, 120)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    # Non-linear composite signal using SIGNEDPOWER
+    # Interaction of trend, macro, and microstructure shocks
+    raw_signal = (SIGNEDPOWER(RANK(trend), 1.5) * 0.5 + 
+                  RANK(usd_delta) * 0.25 - 
+                  RANK(vwap_pressure) * 0.15 - 
+                  SIGNEDPOWER(RANK(amihud_shock), 0.5) * 0.1)
 
-    # 4. Overnight component: Smoothed gap signal with relative volume filter
-    # Increased EMA window to 20 bars to capture persistent overnight sentiment
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+    # Scale by Parkinson volatility to ensure regime-consistent sizing
+    final_signal = raw_signal / (park_vol + 1e-9)
 
-    # 5. Macro-Conditioned Trigger: USDRUB trend direction
-    # USDRUB trend acts as a regime switch, dampening exposure in volatile macro environments
-    usd_delta = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
-    macro_gate = 1.0 + np.sign(usd_delta) * 0.1
-
-    # 6. Composite construction: Integration of signals with volatility dampeners and macro gates
-    # Weights optimized for structural persistence rather than intraday noise
-    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * vol_dampener * macro_gate
-
-    # 7. Final ranking: Rank the combined composite factor
-    return RANK(raw_signal)+    # Smoothing to reduce turnover
+    return RANK(DECAYLINEAR(final_signal, 40))
```

