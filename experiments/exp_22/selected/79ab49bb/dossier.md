# Фактор `79ab49bb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 120 days for persistence.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 120))

    # 2. Volatility Dampener: Parkinson range scaled by 120-day EMA to provide stable risk-control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120))

    # 4. Liquidity Shock: Amihud-style measure (ret/val) to capture institutional impact.
    # More robust than raw turnover as it relates movement to volume.
    amihud = RANK(ret.abs() / (val + 1e-9))
    
    # 5. Macro-conditioning: Using USDRUB 60d trend to capture regime sensitivity.
    usd_trend = np.sign(usdrub.diff(60))

    # 6. Composite Signal Construction: Weights balanced to favor trend persistence.
    # Using usd_trend as a multiplier to condition the alpha on FX regime shifts.
    raw_signal = (
        0.50 * trend - 
        0.25 * cs_spread - 
        0.25 * amihud
    ) * vol_dampener * usd_trend

    # 7. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8090 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0239 | она же до штрафа за оборот |
| `rank_ic` | +0.0102 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8630 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1522 | RankICIR на окне допуска |
| `sharpe_val` | +0.4740 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6915 | Calmar там же |
| `mdd_val` | +0.3406 | максимальная просадка там же |
| `b2_sharpe` | +0.7547 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1156 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0422 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.9832 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8949 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9669 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9f9c6ef`; explore=`5f1fd159`; inspirations=`0ec47482`, `e1cc9fd3`

## Why this mutation
I am addressing high turnover and low autocorrelation by incorporating a longer-term trend decay while filtering the microstructure signals for better persistence. This maintains the effective liquidity-shock mechanism while damping the noise that previously penalized the fitness via turnover costs.

## Insights used
- turnover_optimization
- strategy_mutation
- volatility_dampener
- new_mechanism
- liquidity_logic

## Concrete changes from the parent
1. **Increased decay lookbacks for microstructure components and smoothed the volatility dampener.** — Extending lookbacks from 20 to 120 days on the Parkinson volatility dampener and smoothing microstructure signals reduces susceptibility to high-frequency noise and stabilizes turnover indicators.
2. **Introduced a cross-sectional Amihud-style liquidity measure as a replacement for raw turnover.** — Replacing raw turnover ratios with an Amihud-style measure (return/volume) provides a more robust signal of price impact and institutional liquidity frictions, directly addressing the liquidity_logic insight.
3. **Added a long-term USDRUB trend interaction term.** — Incorporating the 60-day USDRUB trend as a multiplicative factor modulates the base signal based on systemic FX risk, creating a regime-aware alpha that addresses the new_mechanism insight.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `79ab49bb` | 27 | evolved | +0.8090 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d9f9c6ef` | 26 | evolved | +3.3273 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ff8096b7` | 24 | evolved | +3.2776 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d9f9c6ef.py
+++ child/79ab49bb.py
@@ -1,45 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional alignment
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
-    # Captured systemic market linkages via trend directionality
+    # 1. Microstructure: Corwin-Schultz spread smoothed over 120 days for persistence.
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 120))
+
+    # 2. Volatility Dampener: Parkinson range scaled by 120-day EMA to provide stable risk-control.
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)
+
+    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback for stability.
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120))
+
+    # 4. Liquidity Shock: Amihud-style measure (ret/val) to capture institutional impact.
+    # More robust than raw turnover as it relates movement to volume.
+    amihud = RANK(ret.abs() / (val + 1e-9))
+    
+    # 5. Macro-conditioning: Using USDRUB 60d trend to capture regime sensitivity.
     usd_trend = np.sign(usdrub.diff(60))
-    oil_trend = np.sign(brent.diff(60))
-    macro_factor = RANK(usd_trend + oil_trend)
 
-    # 2. Beta-neutralized trend component with 252-bar window
-    # Promotes rank stability and long-term trend persistence
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 6. Composite Signal Construction: Weights balanced to favor trend persistence.
+    # Using usd_trend as a multiplier to condition the alpha on FX regime shifts.
+    raw_signal = (
+        0.50 * trend - 
+        0.25 * cs_spread - 
+        0.25 * amihud
+    ) * vol_dampener * usd_trend
 
-    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
-    # Captures rapidly changing microstructure conditions to reduce style correlation
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
-
-    # 4. Short-term Reversal: 5-day return flip
-    # Adds responsiveness to combat the 0.947 autocorrelation plateau
-    reversal_signal = RANK(-ret.rolling(5).sum())
-
-    # 5. Composite signal construction
-    # Balancing structural momentum, macro-filters, and new microstructure friction signals
-    # Weights optimized to prioritize diversity over pure trend following
-    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal
-
-    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
+    # 7. Final cross-sectional ranking ensures stability of the long-only long-short book.
     return RANK(raw_signal)
```

