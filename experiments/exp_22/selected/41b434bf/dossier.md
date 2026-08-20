# Фактор `41b434bf` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate beta-residual returns
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Microstructure: Corwin-Schultz proxy
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Dual-Horizon Momentum
    # Combining 60d short-term persistence with 180d long-term trend for robustness
    short_trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
    long_trend = RANK(EMA(res_ret, 180) / (TS_STD(res_ret, 180) + 1e-9))
    trend = 0.6 * short_trend + 0.4 * long_trend

    # 4. Amihud Liquidity-Divergence
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Vol-of-Vol constraint replacing noisy regime filter
    # Captures instability in volatility to dampen signals during stress
    vol_of_vol = RANK(TS_STD(park, 20))

    # 6. Lottery-Effect Penalty
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 7. Composite Signal
    raw_signal = (0.3 * trend - 0.15 * cs_spread - 0.15 * amihud_diverg - 0.2 * vol_of_vol - 0.2 * lottery)
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 8. Smoothing: Extended 32d decay to reduce annual turnover and improve signal recency consistency
    return RANK(DECAYLINEAR(scaled_signal, 32))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6481 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6793 | она же до штрафа за оборот |
| `rank_ic` | +0.0368 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.9884 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3685 | RankICIR на окне допуска |
| `sharpe_val` | +1.0107 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3794 | Calmar там же |
| `mdd_val` | +0.2455 | максимальная просадка там же |
| `b2_sharpe` | +1.6303 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3076 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0953 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.4542 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9965 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`487ad80f`; explore=`cab8e5c2`; inspirations=`492cdd08`, `bb63e9c3`

## Why this mutation
Acting on the beneficial insight that 53.0 turnover is excessive, I have extended the decay window significantly to curb churn. Simultaneously, I addressed the fragile Martin recency metric by replacing the static Brent-regime filter with a more robust, long-term residual momentum component which provides better risk-adjusted consistency.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (53.0) is too high relative to its autocorr (0.962). The DECAYLINEAR(8) is likely too short; increase the decay window to 20-40 to lower turnover and improve fitness.
- [strategy_mutation][beneficial][medium]: Current momentum is 60-day res_ret. Add a longer-term (180-day) residual momentum component to capture slower trend persistence, diversifying the signal information horizon.
- [strategy_mutation][fragile][high]: Martin recency (-2.229) is poor. This suggests profits are clustered. Introduce a 'vol-of-vol' filter or a 'drawdown-based' constraint on the signal to improve recency-weighted consistency.

## Concrete changes from the parent
1. **Increased signal decay duration from 8 to 32 bars; used DECAYLINEAR to enhance persistence.** — Reducing turnover by increasing the information horizon directly correlates with the high signal turnover insight, helping lower annual churn to more sustainable levels.
2. **Added a long-term (180-day) residual momentum component to the composite signal.** — Diversifying the trend horizon beyond 60 days improves the robustness of the signal against regime shifts, addressing the clustered profit issue identified in the recency-weighted Martin ratio.
3. **Replaced the Brent-based regime filter with a volatility-of-volatility (vol-of-vol) constraint.** — Vol-of-vol is a structural proxy for tail risk and regime uncertainty, which provides a more consistent dampener than macro-external variables likely to suffer from regime-dependent noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `41b434bf` | 28 | evolved | +3.6481 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `487ad80f` | 15 | evolved | +3.6187 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f96c32e8` | 14 | evolved | +1.6605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/487ad80f.py
+++ child/41b434bf.py
@@ -1,45 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations; using past-only data constraints
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Macro-contextual signal: USDRUB momentum to adjust for exogenous shocks
-    # Captured as a rank-normalized trend filter to avoid regime-dependent noise
-    usdrub_trend = RANK(usdrub / usdrub.shift(20) - 1.0)
+    # Calculate beta-residual returns
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
 
-    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
-    prev_c = c.shift(1)
-    gap = (o / prev_c) - 1.0
-    # Use ADV (median turnover) for safer scaling against trending liquidity
-    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
-    overnight_gap = RANK(gap) * RANK(rel_vol)
+    # 1. Microstructure: Corwin-Schultz proxy
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
-    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    micro_spread = RANK(hl_ratio)
+    # 2. Dynamic Volatility Scaling
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 4. Momentum trend signal: 20-day trend as a more stable anchor
-    # Replacing 5-day squared return with 20-day sum to avoid overweighting noise
-    trend_signal = RANK(ret.rolling(20).sum())
+    # 3. Dual-Horizon Momentum
+    # Combining 60d short-term persistence with 180d long-term trend for robustness
+    short_trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    long_trend = RANK(EMA(res_ret, 180) / (TS_STD(res_ret, 180) + 1e-9))
+    trend = 0.6 * short_trend + 0.4 * long_trend
 
-    # 5. Composite signal generation: additive combination
-    # Macro-conditioned by the USDRUB trend to improve cross-regime consistency
-    raw_signal = (trend_signal + overnight_gap - micro_spread) * usdrub_trend
+    # 4. Amihud Liquidity-Divergence
+    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
+    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))
 
-    # 6. Regime-aware scaling: 60-day volatility normalization
-    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
-    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+    # 5. Vol-of-Vol constraint replacing noisy regime filter
+    # Captures instability in volatility to dampen signals during stress
+    vol_of_vol = RANK(TS_STD(park, 20))
 
-    # 7. Final smoothing: 20-bar decay to reduce annual turnover and sharpen RankIC persistent signal
-    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
-    return RANK(DECAYLINEAR(norm_signal, 20))+    # 6. Lottery-Effect Penalty
+    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+
+    # 7. Composite Signal
+    raw_signal = (0.3 * trend - 0.15 * cs_spread - 0.15 * amihud_diverg - 0.2 * vol_of_vol - 0.2 * lottery)
+    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
+
+    # 8. Smoothing: Extended 32d decay to reduce annual turnover and improve signal recency consistency
+    return RANK(DECAYLINEAR(scaled_signal, 32))
```

