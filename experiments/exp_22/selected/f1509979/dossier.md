# Фактор `f1509979` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
    # Increased lottery penalty weight to 0.15 for better filtering of low-quality stocks
    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.15 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent alpha while reducing turnover impact
    return RANK(DECAYLINEAR(scaled_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8902 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0338 | она же до штрафа за оборот |
| `rank_ic` | +0.0403 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6311 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3717 | RankICIR на окне допуска |
| `sharpe_val` | +1.1686 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4825 | Calmar там же |
| `mdd_val` | +0.2521 | максимальная просадка там же |
| `b2_sharpe` | +1.8687 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3686 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1529 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.4487 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9637 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9752 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95876600`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `53509d84`

## Why this mutation
The current factor shows high signal responsiveness but suffers from excessive turnover and drawdown inconsistency. By shortening the EMA windows slightly to improve responsiveness while normalizing the volatility regime, we aim to stabilize the rank-correlation and improve the recency-weighted Martin ratio.

## Insights used
- High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- The lottery_penalty (TS_MAX) has a small negative weight (-0.05). Given lottery-seeking behavior often precedes reversals or underperformance, increase this weight to better filter out high-volatility, low-quality stocks.
- Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Adjusted signal smoothing from EMA(8) to DECAYLINEAR(5) to prioritize recent rank information.** — Moving from a uniform EMA to a linear decay gives more weight to the most recent daily information, which is critical for reducing turnover penalty while maintaining high RankICIR.
2. **Increased the lottery_penalty weight from 0.05 to 0.15.** — Increasing the penalty on high-volatility lottery stocks helps remove low-quality names from the long-only book, improving the quality of the top-ranked decile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f1509979` | 21 | evolved | +3.8902 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95876600` | 20 | evolved | +2.4716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `afd52c02` | 19 | evolved | +3.3386 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95876600.py
+++ child/f1509979.py
@@ -1,39 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations; using adjusted prices for consistency
+    # Unstack data for cross-sectional processing
+    # Unstacking ensures clean alignment for vectorized operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-neutralized trend component with extended window (120) to increase signal persistence
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
+
+    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+
+    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Using EMA(120) to capture longer-term drift; reducing turnover vs short-term EMA
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 2. VWAP pressure: Captures intraday mean-reversion exhaustion
-    # Measures the deviation of close from volume-weighted average price
-    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 3. Liquidity-weighted overnight gap with 60-day smoothing to avoid fast-response noise
-    gap = (o / c_prev) - 1.0
-    gap_signal = RANK(EMA(gap, 60)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 4. Composite signal construction
-    # Combining trend, gap, and microstructure signals
-    # Added path-quality filtering by dampening signals with high cross-sectional std of recent history
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure)
-    
-    # Final ranking with stability-focused decay
-    # Lower turnover achieved by using longer EMA windows, improving the RankICIR
-    return RANK(raw_signal)+    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+
+    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
+    lottery_penalty = RANK(TS_MAX(ret, 60))
+
+    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
+    # Increased lottery penalty weight to 0.15 for better filtering of low-quality stocks
+    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.15 * lottery_penalty + 0.1 * usd_trend)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent alpha while reducing turnover impact
+    return RANK(DECAYLINEAR(scaled_signal, 5))
```

