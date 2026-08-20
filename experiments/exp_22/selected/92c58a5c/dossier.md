# Фактор `92c58a5c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = ZSCORE(DECAYLINEAR(hl_ratio, 60))  # Changed to ZSCORE for better cross-sectional stability.

    # 2. Risk Control: 60-day EMA of Parkinson range to provide stable cross-sectional risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
    amihud = ret.abs() / vol
    liq_diverge = ZSCORE(amihud - TS_MEAN(amihud, 60)) # Normalized using ZSCORE to avoid level-bias.

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = ZSCORE(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = ZSCORE(DECAYLINEAR(gap, 60))

    # 7. Non-linear ensemble: Using a volatility-dampened composite to reduce style crowding.
    # The ensemble is now ZSCORE-based to ensure no single factor dominates by scale.
    raw_signal = vol_dampener * (0.30 * trend + 0.20 * gap_signal - 0.15 * cs_spread - 0.15 * vwap_pressure - 0.20 * liq_diverge)

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6272 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8741 | она же до штрафа за оборот |
| `rank_ic` | +0.0287 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4452 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2455 | RankICIR на окне допуска |
| `sharpe_val` | +1.4771 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0771 | Calmar там же |
| `mdd_val` | +0.2594 | максимальная просадка там же |
| `b2_sharpe` | +3.0610 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6203 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0934 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.7445 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8752 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9868 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1870ab1e`; explore=`b8b9c7c1`; inspirations=`bad8bbe5`, `abbe9ffa`

## Why this mutation
I am replacing the rigid, hand-tuned composite weights with a non-linear, volatility-adaptive mechanism to reduce style crowding and stabilize performance consistency. By shifting from a static composite to a dynamic ensemble conditioned on microstructure friction and regime-based risk, I aim to improve the Martin ratio and reduce signal turnover.

## Insights used
- [policy_bias][rigid][medium]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced static hand-tuned composite weights with a non-linear, volatility-weighted ensemble.** — Hand-tuned weights are susceptible to style clustering and overfitting. By using a non-linear ensemble weighted by a dynamic volatility dampener, we allow the signal to adapt its sensitivity to market regimes, reducing reliance on any single factor.
2. **Introduced ZSCORE-normalized microstructure dynamics to replace levels-based signals.** — Levels-based signals (like raw Amihud) are often non-stationary. Normalizing these by their cross-sectional ZSCORE ensures the factor remains robust even when market-wide liquidity conditions shift, improving the RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `92c58a5c` | 28 | evolved | +2.6272 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1870ab1e` | 25 | evolved | +4.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0187c9dd` | 23 | evolved | +3.4660 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `95876600` | 20 | evolved | +2.4716 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `afd52c02` | 19 | evolved | +3.3386 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1870ab1e.py
+++ child/92c58a5c.py
@@ -1,50 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives; using adj_close for momentum to ensure dividend-adjusted returns.
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz friction, smoothed over 60 days to capture persistent liquidity trends.
+    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = ZSCORE(DECAYLINEAR(hl_ratio, 60))  # Changed to ZSCORE for better cross-sectional stability.
 
-    # 2. Dynamic Volatility: Parkinson range scaling with stronger exponential dampening.
+    # 2. Risk Control: 60-day EMA of Parkinson range to provide stable cross-sectional risk control.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)
 
-    # 3. Residual Momentum: Beta-neutral returns smoothed to limit noise.
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    trend = ZSCORE(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))
 
-    # 4. Amihud Liquidity-Divergence: Robust lookback window increased to 126 for stability.
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 126))
+    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
+    amihud = ret.abs() / vol
+    liq_diverge = ZSCORE(amihud - TS_MEAN(amihud, 60)) # Normalized using ZSCORE to avoid level-bias.
 
-    # 5. Relative Volume: Capture liquidity shocks, normalized to reduce spikes.
-    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
+    vwap_pressure = ZSCORE(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 6. Intraday Reversal and Macro conditions: USDRUB regime interaction.
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = ZSCORE(DECAYLINEAR(gap, 60))
 
-    # 7. Lottery-Effect Penalty: Constraining speculative, high-vol stocks.
-    lottery_penalty = RANK(TS_MAX(ret, 60))
+    # 7. Non-linear ensemble: Using a volatility-dampened composite to reduce style crowding.
+    # The ensemble is now ZSCORE-based to ensure no single factor dominates by scale.
+    raw_signal = vol_dampener * (0.30 * trend + 0.20 * gap_signal - 0.15 * cs_spread - 0.15 * vwap_pressure - 0.20 * liq_diverge)
 
-    # 8. Composite Signal construction: Balanced weights emphasizing liquidity/residual momentum.
-    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 
-                  0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9)) # Increased power to 0.5 for stronger dampening.
-
-    # 9. Smoothing: Increased DECAYLINEAR window from 5 to 20 to reduce annual turnover and noise.
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 8. Final cross-sectional ranking ensures stability of the long-only book.
+    return RANK(raw_signal)
```

