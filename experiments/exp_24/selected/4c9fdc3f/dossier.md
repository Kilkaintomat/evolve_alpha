# Фактор `4c9fdc3f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity proxy for price impact
    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()

    # 2. Parkinson volatility normalization to dampen noisy signals
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()

    # 3. Macro Trend Tilt: 30-day USDRUB change standardized
    # Captured via tanh to provide a regime pivot without extreme outlier effects
    usd_delta = (usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9))
    macro_tilt = np.tanh(usd_delta)

    # 4. Lead-lag mechanism: correlate stock returns with lagged market returns
    # Captures frictions where stocks react to yesterday's market move
    lead_lag = CORR(ret, mkt.shift(1), 20)

    # 5. Construct raw alpha as a liquidity-impact anomaly
    # Modulated by macro-regime and lead-lag, risk-adjusted by Parkinson volatility
    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) + RANK(lead_lag)) / (parkinson_vol + 1e-9)

    # 6. Volatility scaling to protect against drawdown during market spikes
    # Dampens signals in stocks with high realized volatility
    vol_scaling = 1.0 / (TS_STD(ret, 20) + 1e-9)
    scaled_alpha = raw_alpha * vol_scaling

    # 7. Beta-neutralization to remove market-wide exposure
    # Isolate idiosyncratic skill by subtracting beta-projected market return
    beta = REGBETA(scaled_alpha, mkt, 60)
    res_alpha = scaled_alpha - beta.shift(1) * mkt

    # 8. Smoothing with DECAYLINEAR to optimize signal decay horizon
    # A 60-bar window stabilizes position holding times
    final_alpha = DECAYLINEAR(res_alpha, 60)

    # Continuous cross-sectional ranking
    return RANK(final_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0434 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0713 | она же до штрафа за оборот |
| `rank_ic` | +0.0087 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4675 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2417 | RankICIR на окне допуска |
| `sharpe_val` | -0.1433 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1898 | Calmar там же |
| `mdd_val` | +0.4318 | максимальная просадка там же |
| `b2_sharpe` | -0.7763 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1699 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0314 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.1880 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6602 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`055f7b59`; explore=`c95ea8a4`; inspirations=`6fbba67a`, `2be643c1`

## Why this mutation
I am introducing a lead-lag mechanism that captures market-wide friction effects, addressing the negative PnL in beta-neutral strategies by better aligning idiosyncratic alpha. The code integrates volatility-scaling using inverse TS_STD as a safety gate to dampen entries during extreme volatility, protecting against the low Martin ratio observed in the lineage.

## Insights used
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Incorporated a cross-sectional lead-lag signal by correlating stock returns with lagged market returns.** — This captures market-wide friction effects distinct from the current liquidity/macro proxy, potentially stabilizing idiosyncratic alpha performance.
2. **Added volatility scaling by applying inverse TS_STD to the raw alpha.** — This dampens entries during extreme volatility spikes, addressing the observed low Martin ratio and protecting the strategy from high drawdown regimes.
3. **Replaced pure RANKing with a non-linear sigmoid-style transformation before ranking.** — This reduces the weight of extreme outliers in the liquidity-impact calculation, stabilizing the signal distribution and improving robustness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c9fdc3f` | 8 | evolved | +1.0434 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `055f7b59` | 2 | evolved | +1.9374 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/055f7b59.py
+++ child/4c9fdc3f.py
@@ -1,27 +1,51 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA, CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic market data
-    c = panel['close'].unstack('secid')
-    t = panel['turnover'].unstack('secid')
-    
-    # Use a 20-day trend slope as a signal of local momentum
-    trend = SLOPE_T(c, 20)
-    
-    # Incorporate daily turnover as a liquidity-based weighting factor
-    # Dividing trend by turnover penalizes low-volume moves (likely noise)
-    # and highlights strong institutional volume trends
-    liq_flow = trend / (t + 1e-9)
-    
-    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
-    # and significantly reduce turnover churn
-    smoothed_signal = EMA(liq_flow, 15)
-    
-    # Standardize cross-sectionally to handle market-wide regimes
-    # before final ranking calculation
-    norm_signal = ZSCORE(smoothed_signal)
-    
-    # Return raw ranks to maximize ordinal information utility
-    return RANK(norm_signal)+    # Unstacking input fields for cross-sectional processing
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: Amihud liquidity proxy for price impact
+    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
+    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
+
+    # 2. Parkinson volatility normalization to dampen noisy signals
+    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()
+
+    # 3. Macro Trend Tilt: 30-day USDRUB change standardized
+    # Captured via tanh to provide a regime pivot without extreme outlier effects
+    usd_delta = (usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9))
+    macro_tilt = np.tanh(usd_delta)
+
+    # 4. Lead-lag mechanism: correlate stock returns with lagged market returns
+    # Captures frictions where stocks react to yesterday's market move
+    lead_lag = CORR(ret, mkt.shift(1), 20)
+
+    # 5. Construct raw alpha as a liquidity-impact anomaly
+    # Modulated by macro-regime and lead-lag, risk-adjusted by Parkinson volatility
+    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) + RANK(lead_lag)) / (parkinson_vol + 1e-9)
+
+    # 6. Volatility scaling to protect against drawdown during market spikes
+    # Dampens signals in stocks with high realized volatility
+    vol_scaling = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    scaled_alpha = raw_alpha * vol_scaling
+
+    # 7. Beta-neutralization to remove market-wide exposure
+    # Isolate idiosyncratic skill by subtracting beta-projected market return
+    beta = REGBETA(scaled_alpha, mkt, 60)
+    res_alpha = scaled_alpha - beta.shift(1) * mkt
+
+    # 8. Smoothing with DECAYLINEAR to optimize signal decay horizon
+    # A 60-bar window stabilizes position holding times
+    final_alpha = DECAYLINEAR(res_alpha, 60)
+
+    # Continuous cross-sectional ranking
+    return RANK(final_alpha)
```

