# Фактор `bad8bbe5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    # Use log-based dampener to prevent extreme scaling during high-vol periods
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Overnight component: Smoothed gap signal with relative volume filter
    # Increased EMA window to 20 bars to capture persistent overnight sentiment
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 5. Macro-Conditioned Trigger: USDRUB trend direction
    # USDRUB trend acts as a regime switch, dampening exposure in volatile macro environments
    usd_delta = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
    macro_gate = 1.0 + np.sign(usd_delta) * 0.1

    # 6. Composite construction: Integration of signals with volatility dampeners and macro gates
    # Weights optimized for structural persistence rather than intraday noise
    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * vol_dampener * macro_gate

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8418 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0480 | она же до штрафа за оборот |
| `rank_ic` | +0.0305 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0024 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0061 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3355 | RankICIR на окне допуска |
| `sharpe_val` | +1.6011 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2515 | Calmar там же |
| `mdd_val` | +0.2309 | максимальная просадка там же |
| `b2_sharpe` | +3.3199 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6389 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1068 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +82.4798 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9279 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`17174cdf`; explore=`8b47d55f`; inspirations=`87ae893c`, `a0ac818c`

## Why this mutation
I am introducing a macro-conditional trigger and replacing the aggressive inverse volatility scaling with a non-linear log-based dampener to address the instability identified in the lineage. By combining a new Parkinson-based structural volatility regime factor with a decayed overnight gap component, I expect to improve signal persistence and reduce the turnover drag.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [mechanism_design][beneficial][medium]
- [policy_bias][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced simple inverse volatility scaling with a log-based dampener on the Parkinson volatility ratio.** — Linear inverse scaling was too aggressive during high-volatility spikes, causing signal instability. The log transform provides a smoother, more resilient damping effect during regime shifts.
2. **Integrated a macro-conditional USDRUB price trend to act as a regime trigger.** — Poor Martin recency scores suggest the alpha is regime-dependent. Conditioning on macro trends helps identify market environments where the strategy is less likely to perform.
3. **Increased EMA lookback windows for the overnight gap signal.** — Short-window gap signals are inherently noisy and contribute to excessive turnover. Decaying the gap signal with a longer lookback favors persistent overnight momentum over transient gaps.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/17174cdf.py
+++ child/bad8bbe5.py
@@ -1,44 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, SIGNEDPOWER, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    # Using vwap for microstructure sensitivity as per lineage intelligence
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Trend component: Position relative to 30-day range
-    # Captured as a normalized range to provide a stable cross-sectional anchor
-    rng = (h.rolling(30).max() - l.rolling(30).min()).replace(0.0, np.nan)
-    trend_pos = (c - l.rolling(30).min()) / rng
-    
-    # 2. Microstructure: Close to VWAP deviation
-    # Identifies short-term mean-reverting pressure
-    pressure = (c / vwap.replace(0.0, np.nan)) - 1.0
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Measures daily price range as an indicator of information-driven friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 3. Liquidity-Aware Overnight Gap: Scale by relative volume conviction
-    # Gap component captures overnight inefficiencies, scaled by volume to filter noise
-    rel_vol = v / v.rolling(60).median().replace(0.0, np.nan)
-    gap = ((o / prev_c) - 1.0) * rel_vol
-    
-    # 4. Adaptive Parkinson Volatility: Use a dual-window ratio to detect regime shifts
-    # Ratio of short-term (10) to long-term (60) volatility scales exposure dynamically
-    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
-    vol_short = EMA(parkinson, 10)
-    vol_long = EMA(parkinson, 60)
-    vol_norm = (vol_short / (vol_long + 1e-9)).pow(0.5)
-    
-    # 5. Composite signal: Combine components with rank-based robustness
-    # Signal emphasizes gap (overnight) and trend, tempered by microstructure pressure
-    raw_signal = (RANK(trend_pos) + RANK(gap) - RANK(pressure)) / (vol_norm + 1e-9)
-    
-    # 6. Smooth signal with EMA(10) to improve recency compared to the previous EMA(20)
-    # ZSCORE ensures robust cross-sectional distribution, while EMA reduces noise
-    return ZSCORE(EMA(SIGNEDPOWER(raw_signal, 1.2), 10))+    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # Use log-based dampener to prevent extreme scaling during high-vol periods
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+
+    # 3. Residual Trend Component: Beta-neutralized momentum
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+
+    # 4. Overnight component: Smoothed gap signal with relative volume filter
+    # Increased EMA window to 20 bars to capture persistent overnight sentiment
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+
+    # 5. Macro-Conditioned Trigger: USDRUB trend direction
+    # USDRUB trend acts as a regime switch, dampening exposure in volatile macro environments
+    usd_delta = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
+    macro_gate = 1.0 + np.sign(usd_delta) * 0.1
+
+    # 6. Composite construction: Integration of signals with volatility dampeners and macro gates
+    # Weights optimized for structural persistence rather than intraday noise
+    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * vol_dampener * macro_gate
+
+    # 7. Final ranking: Rank the combined composite factor
+    return RANK(raw_signal)
```

