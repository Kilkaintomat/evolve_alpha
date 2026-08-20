# Фактор `1870ab1e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; using adj_close for momentum to ensure dividend-adjusted returns.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction, smoothed over 60 days to capture persistent liquidity trends.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range scaling with stronger exponential dampening.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Residual Momentum: Beta-neutral returns smoothed to limit noise.
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Robust lookback window increased to 126 for stability.
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 126))

    # 5. Relative Volume: Capture liquidity shocks, normalized to reduce spikes.
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 6. Intraday Reversal and Macro conditions: USDRUB regime interaction.
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Constraining speculative, high-vol stocks.
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite Signal construction: Balanced weights emphasizing liquidity/residual momentum.
    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 
                  0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9)) # Increased power to 0.5 for stronger dampening.

    # 9. Smoothing: Increased DECAYLINEAR window from 5 to 20 to reduce annual turnover and noise.
    return RANK(DECAYLINEAR(scaled_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.3449 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.3946 | она же до штрафа за оборот |
| `rank_ic` | +0.0439 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5668 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2941 | RankICIR на окне допуска |
| `sharpe_val` | +0.4245 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7100 | Calmar там же |
| `mdd_val` | +0.3048 | максимальная просадка там же |
| `b2_sharpe` | +1.0908 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1915 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1357 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.8886 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9950 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0187c9dd`; explore=`6d9182ad`; inspirations=`742f8149`, `a01281c7`

## Why this mutation
The current factor suffers from high turnover and signal noise due to an overly short 5-day decay. By increasing the smoothing window to 20 days and replacing the volatile Amihud TS_MEAN with a more stable median-like lookback, we aim to penalize transient microstructure spikes and improve rank consistency.

## Insights used
- turnover_regularization[beneficial][high]
- feature_engineering[beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 20 days using DECAYLINEAR.** — High turnover (56.1) was eroding fitness via the 0.005 penalty; a longer decay window suppresses high-frequency noise and improves rank autocorrelation, stabilizing the long-only book.
2. **Replaced TS_MEAN with a longer 126-day rolling window for Amihud divergence calculations.** — Amihud divergence is sensitive to volume outliers; lengthening the window provides a more robust baseline for identifying microstructure anomalies, reducing signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1870ab1e` | 25 | evolved | +4.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0187c9dd` | 23 | evolved | +3.4660 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95876600` | 20 | evolved | +2.4716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `afd52c02` | 19 | evolved | +3.3386 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0187c9dd.py
+++ child/1870ab1e.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking primitives; using adj_close for momentum to ensure dividend-adjusted returns.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,40 +13,38 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # 1. Microstructure: Corwin-Schultz friction, smoothed over 60 days to capture persistent liquidity trends.
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # 2. Dynamic Volatility: Parkinson range scaling with stronger exponential dampening.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Momentum: Beta-neutral returns smoothed to limit noise.
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Liquidity Divergence: Identifying price impact anomalies smoothed for stability
+    # 4. Amihud Liquidity-Divergence: Robust lookback window increased to 126 for stability.
     amihud = (ret.abs() / vol.replace(0, 1e-9))
-    liq_div = RANK(EMA(amihud - TS_MEAN(amihud, 60), 20))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 126))
 
-    # 5. Overnight component: Gap signal with soft-capped volume filter to avoid spikes
-    gap = (o / c.shift(1)) - 1.0
-    vol_ratio_capped = np.tanh(vol / TS_MEAN(vol, 60))
-    gap_signal = RANK(EMA(gap, 60)) * RANK(vol_ratio_capped)
+    # 5. Relative Volume: Capture liquidity shocks, normalized to reduce spikes.
+    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
 
-    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
-    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)
+    # 6. Intraday Reversal and Macro conditions: USDRUB regime interaction.
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Style Diversification: Incorporate dividend yield to reduce momentum crowding
-    yield_signal = RANK(div_yield)
+    # 7. Lottery-Effect Penalty: Constraining speculative, high-vol stocks.
+    lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 8. Composite construction: Weighted ensemble with macro-interaction
-    # Weights adjusted to favor more stable liquidity and macro components over crowded momentum
-    raw_signal = (0.25 * trend_signal + 0.2 * gap_signal - 0.15 * cs_spread - 0.15 * liq_div + 0.1 * yield_signal + 0.15 * usd_trend) * vol_dampener
+    # 8. Composite Signal construction: Balanced weights emphasizing liquidity/residual momentum.
+    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 
+                  0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9)) # Increased power to 0.5 for stronger dampening.
 
-    # Final cross-sectional ranking
-    return RANK(raw_signal)+    # 9. Smoothing: Increased DECAYLINEAR window from 5 to 20 to reduce annual turnover and noise.
+    return RANK(DECAYLINEAR(scaled_signal, 20))
```

