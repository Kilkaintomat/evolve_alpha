# Фактор `e9350316` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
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
    # Alignment is critical for vector-based cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 20d EMA to track friction; prevents excessive noise from intraday data
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure
    # Parkinson range scaling used to estimate volatility regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum
    # Increased beta window to 120d for better persistence and precision
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend signal
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Relative Lottery-Effect Penalty
    # Normalize extreme returns by local volatility to detect abnormal lottery behavior
    lottery_penalty = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))

    # 8. Composite Signal construction
    # Rebalanced weights for improved style robustness
    # Increased intraday weight to target shorter-term mean reversion
    raw_signal = (
        0.25 * trend_signal - 
        0.15 * cs_spread - 
        0.20 * amihud_divergence + 
        0.25 * intraday_rev - 
        0.10 * lottery_penalty + 
        0.05 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Increased DECAYLINEAR window to 20 to reduce turnover impact
    # This stabilizes the rank-ordering of the long-only book
    return RANK(DECAYLINEAR(scaled_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9594 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0296 | она же до штрафа за оборот |
| `rank_ic` | +0.0403 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1863 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3186 | RankICIR на окне допуска |
| `sharpe_val` | +0.9593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2991 | Calmar там же |
| `mdd_val` | +0.2627 | максимальная просадка там же |
| `b2_sharpe` | +1.8542 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3454 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1296 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.1147 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9892 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9054 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e1d7e2b5`; explore=`f1509979`; inspirations=`38222bbe`, `74fafae8`

## Why this mutation
Increased the smoothing horizon to 20 bars to mitigate excessive turnover, and replaced the rigid static lottery penalty with a relative measure scaled by volatility to better identify abnormal speculative behavior.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [parameter_tuning][beneficial][low]

## Concrete changes from the parent
1. **Increased signal smoothing horizon.** — Increased the DECAYLINEAR window from 5 to 20 to significantly reduce signal churn and associated transaction costs, as suggested by the high turnover metrics.
2. **Implemented a relative volatility-scaled lottery penalty.** — Replaced the static TS_MAX penalty with a measure normalized by local volatility to distinguish between stocks that are consistently high-vol and those exhibiting abnormal lottery-seeking spikes.
3. **Extended beta-estimation window.** — Increased REGBETA window to 120 days to improve the precision of beta-residual returns, providing a more stable basis for alpha signal calculation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e9350316` | 24 | evolved | +3.9594 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e1d7e2b5` | 23 | evolved | +3.6444 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e1d7e2b5.py
+++ child/e9350316.py
@@ -5,7 +5,7 @@
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    # Unstacking ensures alignment for vectorized operations across the panel
+    # Alignment is critical for vector-based cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -16,48 +16,48 @@
     usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Tracks price impact; EMA(20) provides stable smoothing
+    # Use 20d EMA to track friction; prevents excessive noise from intraday data
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility: Parkinson range scaling
-    # Captures current volatility relative to longer-term regime (120d)
+    # 2. Dynamic Volatility Term Structure
+    # Parkinson range scaling used to estimate volatility regimes
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutralized momentum (60d)
-    # Normalizing by standard deviation improves signal-to-noise ratio
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutralized momentum
+    # Increased beta window to 120d for better persistence and precision
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
     res_ret = ret - beta * mkt_ret
     trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Detects liquidity shocks using 60d mean
+    # 4. Amihud Liquidity-Divergence
     amihud = (ret.abs() / vol.replace(0, 1e-9))
     amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Intraday Reversal: Exploiting the open-to-close price gap
-    # Captures intraday mean-reversion tendencies
+    # 5. Intraday Reversal
     intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
+    # 6. Macro-Conditioning: USDRUB trend signal
     usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
-    lottery_penalty = RANK(TS_MAX(ret, 60))
+    # 7. Relative Lottery-Effect Penalty
+    # Normalize extreme returns by local volatility to detect abnormal lottery behavior
+    lottery_penalty = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))
 
-    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
-    # Increased macro/liquidity weights to reduce momentum crowding
+    # 8. Composite Signal construction
+    # Rebalanced weights for improved style robustness
+    # Increased intraday weight to target shorter-term mean reversion
     raw_signal = (
-        0.15 * trend_signal - 
-        0.20 * cs_spread - 
+        0.25 * trend_signal - 
+        0.15 * cs_spread - 
         0.20 * amihud_divergence + 
-        0.20 * intraday_rev - 
-        0.05 * lottery_penalty + 
-        0.20 * usd_trend
+        0.25 * intraday_rev - 
+        0.10 * lottery_penalty + 
+        0.05 * usd_trend
     )
     scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
 
-    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent recency and minimize churn
-    # Provides faster response to information than EMA(8)
-    return RANK(DECAYLINEAR(scaled_signal, 5))+    # 9. Smoothing: Increased DECAYLINEAR window to 20 to reduce turnover impact
+    # This stabilizes the rank-ordering of the long-only book
+    return RANK(DECAYLINEAR(scaled_signal, 20))
```

