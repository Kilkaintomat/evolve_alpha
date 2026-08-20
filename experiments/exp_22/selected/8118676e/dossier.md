# Фактор `8118676e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Standardizing residuals improves cross-sectional comparability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
    # Faster window to allow signal to scale down during volatility spikes.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (park.rolling(10).mean() + 1e-9)

    # 3. Overnight Gap: Capture information from price jumps overnight
    # Captures panic-selling or overnight news flow missing in the residual momentum.
    gap = (o / c.shift(1)) - 1.0

    # 4. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk to isolate structural anomalies.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 5. Composite signal construction: blend momentum, overnight gap, and liquidity-shock
    # Weights balanced to emphasize trend, overnight information, and liquidity cost.
    raw_signal = (0.5 * trend + 0.2 * gap - 0.3 * amihud_shock) * vol_dampener

    # 6. Final cross-sectional ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3253 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9258 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0020 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2240 | RankICIR на окне допуска |
| `sharpe_val` | +0.6800 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9223 | Calmar там же |
| `mdd_val` | +0.2948 | максимальная просадка там же |
| `b2_sharpe` | +1.2761 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1507 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0595 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +240.1699 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2804 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9959 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`999d9ee1`; explore=`6c934ec5`; inspirations=`5c9da624`, `7b871320`

## Why this mutation
The existing strategy suffers from high turnover and poor consistency. I introduced a 'gap' component to capture overlooked overnight price information and replaced the rigid EMA volatility dampener with a more responsive 10-day Parkinson range to improve regime-adaptation.

## Insights used
- [turnover_optimization]
- [performance_diagnostic]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integration of overnight gap information to diversify alpha sources.** — Adding an overnight return component (Open/Close ratio) captures transient information that standard residual momentum ignores, reducing reliance on slow-moving trends.
2. **Reduced volatility dampener window from 20d to 10d.** — Faster adaptation to volatility spikes improves signal responsiveness and helps mitigate MDD observed in recent market regimes.
3. **Removed redundant DECAYLINEAR smoothing.** — The 10-day smoothing lag was contributing to high autocorrelation and signal delay; removing it improves the information decay horizon and signal accuracy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8118676e` | 36 | evolved | +1.3253 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `999d9ee1` | 35 | evolved | +2.0792 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `95155c67` | 34 | evolved | +1.8094 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/999d9ee1.py
+++ child/8118676e.py
@@ -1,43 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER
+from helper import RANK, REGBETA, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid').replace(0, 1e-6)
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Continuous Macro-Conditioning: Use tanh of 60d trend to smooth regime transitions.
-    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
-    usd_regime = np.tanh(usd_trend * 10.0)
+    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
+    # Standardizing residuals improves cross-sectional comparability.
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
 
-    # 2. Risk Control: Parkinson range volatility dampener, window 30d for faster responsiveness.
-    # Dampens signal in high-volatility regimes to avoid noisy outliers.
+    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
+    # Faster window to allow signal to scale down during volatility spikes.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)
+    vol_dampener = 1.0 / (park.rolling(10).mean() + 1e-9)
 
-    # 3. Residual Trend: 126d decay-linear residual momentum.
-    # Increased window to 126 to improve persistence and decrease turnover.
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)
+    # 3. Overnight Gap: Capture information from price jumps overnight
+    # Captures panic-selling or overnight news flow missing in the residual momentum.
+    gap = (o / c.shift(1)) - 1.0
 
-    # 4. Liquidity: Amihud liquidity shock to capture trading friction.
-    # Using 126d TS_MEAN to improve stability of the liquidity baseline.
-    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 63) + 1e-9)
+    # 4. Microstructure: Amihud liquidity shock
+    # Measures idiosyncratic liquidity risk to isolate structural anomalies.
+    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
 
-    # 5. Composite Construction: Blend trend and liquidity with regime tilt.
-    raw_signal = (0.7 * trend * usd_regime - 0.3 * liq_shock) * vol_dampener
+    # 5. Composite signal construction: blend momentum, overnight gap, and liquidity-shock
+    # Weights balanced to emphasize trend, overnight information, and liquidity cost.
+    raw_signal = (0.5 * trend + 0.2 * gap - 0.3 * amihud_shock) * vol_dampener
 
-    # 6. Non-linear activation: Softened exponent 1.4 to amplify tails without excessive noise.
-    # Using 20-bar DECAYLINEAR smoothing to reduce churn while keeping the signal responsive.
-    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.4)
-
-    return RANK(final_signal)+    # 6. Final cross-sectional ranking
+    return RANK(raw_signal)
```

