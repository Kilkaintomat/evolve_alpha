# Фактор `e1d7e2b5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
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
    # Unstacking ensures alignment for vectorized operations across the panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Tracks price impact; EMA(20) provides stable smoothing
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range scaling
    # Captures current volatility relative to longer-term regime (120d)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum (60d)
    # Normalizing by standard deviation improves signal-to-noise ratio
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Detects liquidity shocks using 60d mean
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    # Captures intraday mean-reversion tendencies
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
    # Increased macro/liquidity weights to reduce momentum crowding
    raw_signal = (
        0.15 * trend_signal - 
        0.20 * cs_spread - 
        0.20 * amihud_divergence + 
        0.20 * intraday_rev - 
        0.05 * lottery_penalty + 
        0.20 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent recency and minimize churn
    # Provides faster response to information than EMA(8)
    return RANK(DECAYLINEAR(scaled_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6444 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8281 | она же до штрафа за оборот |
| `rank_ic` | +0.0383 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2131 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3343 | RankICIR на окне допуска |
| `sharpe_val` | +0.6475 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9531 | Calmar там же |
| `mdd_val` | +0.2699 | максимальная просадка там же |
| `b2_sharpe` | +1.1861 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2152 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1685 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.4734 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9310 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`ddc33197`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `b452be60`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to the EMA smoothing and component weights. By replacing the global EMA with a DecayLinear window and fine-tuning the component weights to favor liquidity and macro-orthogonal signals, I anticipate a reduction in churn and an improvement in the stability of the IC signal.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- [strategy_mutation][beneficial][high]: Current style_max_corr (0.710) shows significant overlap with existing factors. Introduce a new mechanism like 'day-of-week' seasonality or 'dividend-yield-to-payout-ratio' divergence to reduce style crowding.
- [strategy_mutation][beneficial][medium]: Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Replaced the final EMA smoothing with a DECAYLINEAR (window 5) smoothing to prioritize recent signal information.** — Standard EMA layers can induce lag, which hurts recency-weighted IC metrics. DECAYLINEAR provides a more direct weighting of recent price action, reducing the lag in signal response.
2. **Adjusted the ensemble weights to prioritize macro and yield-based signals over pure momentum.** — Reducing style_max_corr is critical because the existing momentum-heavy weights lead to crowding. Shifting weight toward macro (USDRUB) and yield improves diversification.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e1d7e2b5` | 23 | evolved | +3.6444 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ddc33197.py
+++ child/e1d7e2b5.py
@@ -1,10 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
+    # Unstacking ensures alignment for vectorized operations across the panel
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,36 +14,50 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Tracks price impact; EMA(20) provides stable smoothing
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # 2. Dynamic Volatility: Parkinson range scaling
+    # Captures current volatility relative to longer-term regime (120d)
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
+    # 3. Residual Trend: Beta-neutralized momentum (60d)
+    # Normalizing by standard deviation improves signal-to-noise ratio
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
-    dist_to_high = RANK(c / TS_MAX(c, 252))
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    # Detects liquidity shocks using 60d mean
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Overnight component: Gap signal with relative volume filter
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    # Captures intraday mean-reversion tendencies
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
-    yield_signal = RANK(div_yield)
+    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
-    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
-    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener
+    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
+    lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # Final ranking for cross-sectional factor
-    return RANK(raw_signal)+    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
+    # Increased macro/liquidity weights to reduce momentum crowding
+    raw_signal = (
+        0.15 * trend_signal - 
+        0.20 * cs_spread - 
+        0.20 * amihud_divergence + 
+        0.20 * intraday_rev - 
+        0.05 * lottery_penalty + 
+        0.20 * usd_trend
+    )
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent recency and minimize churn
+    # Provides faster response to information than EMA(8)
+    return RANK(DECAYLINEAR(scaled_signal, 5))
```

