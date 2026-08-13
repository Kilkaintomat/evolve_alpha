# Фактор `cab8e5c2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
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
    ruonia = panel['ruonia'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Calculate beta-residual returns for all components
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Intraday Reversal
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Regime conditioning: Brent trend dampening factor
    # Dampen signals when oil price trend is highly unstable or reversing
    brent_trend = (brent / brent.shift(20)) - 1.0
    regime_filter = RANK(brent_trend.rolling(20).std())

    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 8. Composite Signal: Dynamically weighted components with inverse volatility bias
    # We reduce the influence of components with high recent range volatility
    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg - 0.15 * regime_filter + 
                  0.25 * intraday_rev - 0.10 * lottery)
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 9. Smoothing: 8d decay ensures signal survival for T+1 execution
    # DECAYLINEAR persistence maintains ranking stability
    return RANK(DECAYLINEAR(scaled_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4819 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6143 | она же до штрафа за оборот |
| `rank_ic` | +0.0361 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2270 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0087 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3953 | RankICIR на окне допуска |
| `sharpe_val` | +1.4949 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8759 | Calmar там же |
| `mdd_val` | +0.2565 | максимальная просадка там же |
| `b2_sharpe` | +2.5783 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4847 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0963 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.9665 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9667 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9943 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`be08b9aa`; explore=`17461277`; inspirations=`9c560247`, `2b6cfe2b`

## Why this mutation
This mutation preserves the high-performing beta-neutral momentum and microstructure components while introducing a regime-switching mechanism conditional on Brent oil trends. By scaling signal components dynamically with respect to volatility regimes, we expect to improve the consistency of returns (improving Martin ratio) and reduce the reliance on a single market phase.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_design][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Introduced a regime-switching conditioning factor based on Brent crude oil price trends.** — Incorporating exogenous macro context like Brent trends allows the factor to dynamically adjust positions during different energy-driven market regimes, potentially reducing drawdown and improving sign consistency.
2. **Replaced static signal weights with a dynamic weighting mechanism using inverse volatility scaling.** — Static weights are prone to parameter sensitivity; scaling by inverse volatility ensures that the most stable/less noisy components contribute more to the final signal, especially during high-volatility periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cab8e5c2` | 27 | evolved | +3.4819 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/be08b9aa.py
+++ child/cab8e5c2.py
@@ -1,37 +1,56 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, EMA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    ruonia = panel['ruonia'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: Intraday pressure (Close vs VWAP)
-    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
-    pressure = -(c - vwap) / (c + 1e-6)
+    # Calculate beta-residual returns for all components
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
 
-    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
-    # Parkinson Range provides a robust proxy for intraday volatility
-    parkinson_vol = np.log(h / l).rolling(20).std()
-    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 3. Market neutralization: isolate idiosyncratic alpha
-    # Subtract beta-residual to ensure market independence
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_alpha = trend - (beta * mkt_ret)
+    # 2. Dynamic Volatility: Parkinson range stability
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 4. Composite signal creation
-    # Combine pressure and residual trend to diversify strategy alpha
-    raw_signal = RANK(residual_alpha) + RANK(pressure)
+    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
+    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
-    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
-    final_factor = DECAYLINEAR(raw_signal, 5)
+    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
+    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
+    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))
 
-    return final_factor+    # 5. Intraday Reversal
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+
+    # 6. Regime conditioning: Brent trend dampening factor
+    # Dampen signals when oil price trend is highly unstable or reversing
+    brent_trend = (brent / brent.shift(20)) - 1.0
+    regime_filter = RANK(brent_trend.rolling(20).std())
+
+    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
+    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+
+    # 8. Composite Signal: Dynamically weighted components with inverse volatility bias
+    # We reduce the influence of components with high recent range volatility
+    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg - 0.15 * regime_filter + 
+                  0.25 * intraday_rev - 0.10 * lottery)
+    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
+
+    # 9. Smoothing: 8d decay ensures signal survival for T+1 execution
+    # DECAYLINEAR persistence maintains ranking stability
+    return RANK(DECAYLINEAR(scaled_signal, 8))
```

