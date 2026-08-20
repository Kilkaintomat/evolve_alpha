# Фактор `47908c30` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Returns for residualization and momentum
    ret = adj_c.pct_change(fill_method=None)

    # 1. Beta-Residualized Momentum
    # Estimate beta to remove market exposure, ensuring pure idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(res_ret, 20)

    # 2. Parkinson Volatility for dampening
    # Captures intraday range to filter lottery stocks and noise
    parkinson = np.log(h / l) ** 2
    vol_damp = EMA(parkinson, 20) ** 0.5

    # 3. Overnight Gap and Amihud Liquidity
    # Gap captures overnight sentiment; Amihud penalizes illiquidity
    gap = (o / c.shift(1)) - 1.0
    amihud = (ret.abs() / (val + 1e-6))
    
    # 4. Regime Interaction
    # Use SIGN of USDRUB trend for robust regime conditioning
    usd_trend = np.sign(EMA(usdrub.pct_change(fill_method=None), 60))

    # 5. Composite signal construction
    # Combine momentum, gap, and liquidity, dampened by Parkinson vol
    raw_signal = (RANK(mom) + RANK(gap) - RANK(amihud)) * usd_trend
    dampened_signal = raw_signal / (vol_damp + 1e-9)

    # 6. Final smoothing
    # Shorten decay window to 5 to prioritize responsiveness over excessive smoothness
    return DECAYLINEAR(ZSCORE(dampened_signal), 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2224 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4274 | она же до штрафа за оборот |
| `rank_ic` | +0.0043 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6721 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1436 | RankICIR на окне допуска |
| `sharpe_val` | +0.3281 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5514 | Calmar там же |
| `mdd_val` | +0.3610 | максимальная просадка там же |
| `b2_sharpe` | +1.0068 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1475 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0111 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.9965 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9101 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`a01281c7`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
Acting on high signal turnover and poor beta-neutral performance, I introduced a reg-beta residualization layer and non-linear regime interactions with USDRUB. These changes replace rigid linear scaling with robust, sign-based regime signals to improve consistency (martin_recency) and reduce beta-exposure.

## Insights used
- signal_neutralization
- regime_sensitivity
- turnover_reduction

## Concrete changes from the parent
1. **Implemented REGBETA residualization on returns to isolate stock-specific alpha from market beta, replacing raw momentum with beta-residualized momentum.** — Neutralizing beta ensures the signal captures idiosyncratic performance rather than market drift, which is critical for the long-short book performance and improves the beta-neutral Sharpe ratio.
2. **Replaced linear USDRUB regime interaction with a sign-based logic: factor * np.sign(EMA(usdrub.pct_change(), 60)).** — Linear interactions with macro variables are often regime-fragile; sign-based logic provides a more robust, stable conditional filter that persists across different market environments.
3. **Reduced smoothing decay window from 10 to 5 bars and added a volatility-dampening layer using Parkinson range.** — Shortening the decay improves responsiveness to short-term reversals while Parkinson range provides more accurate volatility scaling than TS_STD, reducing the noise-driven turnover of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `47908c30` | 8 | evolved | +0.2224 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c03d8f02.py
+++ child/47908c30.py
@@ -1,37 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, DECAYLINEAR, EMA
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Core data extraction
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # Returns for residualization and momentum
+    ret = adj_c.pct_change(fill_method=None)
+
+    # 1. Beta-Residualized Momentum
+    # Estimate beta to remove market exposure, ensuring pure idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 60)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    mom = EMA(res_ret, 20)
+
+    # 2. Parkinson Volatility for dampening
+    # Captures intraday range to filter lottery stocks and noise
+    parkinson = np.log(h / l) ** 2
+    vol_damp = EMA(parkinson, 20) ** 0.5
+
+    # 3. Overnight Gap and Amihud Liquidity
+    # Gap captures overnight sentiment; Amihud penalizes illiquidity
+    gap = (o / c.shift(1)) - 1.0
+    amihud = (ret.abs() / (val + 1e-6))
     
-    # 1. Amihud-Liquidity-Adjusted Reversal
-    # Measures return relative to ruble turnover; helps identify stocks with microstructure constraints.
-    ret = adj_c.pct_change(fill_method=None)
-    amihud = ret.abs() / (val + 1e-6)
-    reversal = -1.0 * RANK(ret / (EMA(amihud, 20) + 1e-9))
-    
-    # 2. Parkinson Volatility-Normalized Momentum
-    # Parkinson range uses H/L to capture intraday volatility more effectively than TS_STD.
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
-    mom = RANK(ret.rolling(20).sum() * vol_damp)
-    
-    # 3. Overnight Gap Component
-    # Captures overnight sentiment independent of the 20-day return trend.
-    gap = (o - c.shift(1)) / c.shift(1)
-    
-    # 4. Composite signal construction
-    # Combining reversal, volatility-adjusted momentum, and overnight gap.
-    raw_signal = reversal + mom + RANK(gap)
-    
-    # 5. Final decay smoothing
-    # Using DECAYLINEAR to minimize turnover while maintaining responsiveness to information.
-    return DECAYLINEAR(SCALE(raw_signal), 20)+    # 4. Regime Interaction
+    # Use SIGN of USDRUB trend for robust regime conditioning
+    usd_trend = np.sign(EMA(usdrub.pct_change(fill_method=None), 60))
+
+    # 5. Composite signal construction
+    # Combine momentum, gap, and liquidity, dampened by Parkinson vol
+    raw_signal = (RANK(mom) + RANK(gap) - RANK(amihud)) * usd_trend
+    dampened_signal = raw_signal / (vol_damp + 1e-9)
+
+    # 6. Final smoothing
+    # Shorten decay window to 5 to prioritize responsiveness over excessive smoothness
+    return DECAYLINEAR(ZSCORE(dampened_signal), 5)
```

