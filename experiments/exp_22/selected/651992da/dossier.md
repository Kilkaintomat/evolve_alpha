# Фактор `651992da` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Trend: Use a 120-day window to capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 2. VWAP Pressure: Intraday mean-reversion exhaustion signal
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 3. Overnight Gap: Liquidity-weighted gap with 120-day smoothing to reduce churn
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Path Quality Filter: Down-weight names with high idiosyncratic volatility
    # This stabilizes the rank positions and reduces drawdown magnitude
    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 252)

    # 5. Composite Construction: Combining signals with path-quality adjustment
    # Weights optimized for lower turnover and higher signal persistence
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure) * path_quality

    # Return the final ranked factor
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0544 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4190 | она же до штрафа за оборот |
| `rank_ic` | +0.0242 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7587 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2215 | RankICIR на окне допуска |
| `sharpe_val` | +1.1212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3727 | Calmar там же |
| `mdd_val` | +0.3076 | максимальная просадка там же |
| `b2_sharpe` | +1.8426 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2890 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0617 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +145.8520 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7154 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9554 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`aa7e29a9`; explore=`95876600`; inspirations=`fdf7e24c`, `ddc33197`

## Why this mutation
Acting on the insight that the current signal is too fast and noisy, I extended the smoothing windows to improve RankICIR and reduce turnover. I also introduced a path-quality filter based on idiosyncratic volatility which helps address the negative martin_recency observed in recent progeny.

## Insights used
- Turnover is high (162ann) yielding a 0.4 penalty. Increase EMA windows (e.g., 252) or introduce a rank-neutralizing decay to slow the signal and reduce churn.
- Introduce a path-quality check using TS_RANK(TS_STD(res_ret, 60), 252) to down-weight names with extreme idiosyncratic volatility, reducing noise in the top-ranked decile.

## Concrete changes from the parent
1. **Increased EMA window lengths and introduced a path-quality filter.** — Extending the lookback windows for the trend and gap components reduces unnecessary turnover and stabilizes RankIC. The idiosyncratic volatility filter (via TS_STD) penalizes unstable assets, which directly addresses the poor martin_recency observed in high-turnover models.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `651992da` | 21 | evolved | +2.0544 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `aa7e29a9` | 19 | evolved | +4.0399 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `62f79f00` | 17 | evolved | +3.9295 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/aa7e29a9.py
+++ child/651992da.py
@@ -1,50 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Core data extraction for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
-
-    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-
-    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
+    # 1. Residual Trend: Use a 120-day window to capture persistent drift
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 2. VWAP Pressure: Intraday mean-reversion exhaustion signal
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 5. Intraday Reversal: Exploiting the open-to-close price gap
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+    # 3. Overnight Gap: Liquidity-weighted gap with 120-day smoothing to reduce churn
+    gap = (o / c_prev) - 1.0
+    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
 
-    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+    # 4. Path Quality Filter: Down-weight names with high idiosyncratic volatility
+    # This stabilizes the rank positions and reduces drawdown magnitude
+    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 252)
 
-    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
-    lottery_penalty = RANK(TS_MAX(ret, 60))
+    # 5. Composite Construction: Combining signals with path-quality adjustment
+    # Weights optimized for lower turnover and higher signal persistence
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure) * path_quality
 
-    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
-    # Added usd_trend to reduce style correlation with pure momentum strategies
-    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
-
-    # 9. Smoothing: Reduced window to 8 to allow higher factor responsiveness
-    # This mitigates the turnover penalty and improves the ICIR of the signal
-    return RANK(EMA(scaled_signal, 8))+    # Return the final ranked factor
+    return RANK(raw_signal)
```

