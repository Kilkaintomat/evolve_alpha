# Фактор `3e3ab1af` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive series to cross-sectional frames
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid').replace(0, np.nan)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)

    # 1. Beta-Residualized Momentum: Isolate idiosyncratic price trends
    # Using 20-day window to capture short-term microstructure-driven trends while removing beta index exposure
    ret = adj_c.pct_change()
    beta = REGBETA(ret, mkt_ret, 20)
    beta_residual = ret - beta.shift(1) * mkt_ret
    mom = beta_residual.rolling(20).sum()

    # 2. Dynamic Amihud Illiquidity: Adaptive liquidity shock detection
    # Dividing by 60-day rolling median value provides a normalized shock signal
    illiquidity = abs(ret) / (val + 1e-6)
    med_illiquidity = illiquidity.rolling(60).median()
    micro_signal = -RANK(illiquidity / (med_illiquidity + 1e-9))

    # 3. Sentiment: Z-scored overnight gap
    # Captures mean-reversion potential in overnight volatility
    gap = (o / c.shift(1)) - 1.0
    sentiment = ZSCORE(gap)

    # 4. Composite signal construction
    # Additive signal construction maintains sensitivity to all three components
    raw_signal = micro_signal + sentiment + RANK(mom)

    # 5. Decay smoothing for turnover management
    # Using 10-day DECAYLINEAR to balance turnover penalty with signal decay horizon
    return DECAYLINEAR(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0095 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1817 | она же до штрафа за оборот |
| `rank_ic` | +0.0218 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5988 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1644 | RankICIR на окне допуска |
| `sharpe_val` | +0.7973 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0674 | Calmar там же |
| `mdd_val` | +0.3089 | максимальная просадка там же |
| `b2_sharpe` | +1.8945 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3212 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0502 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.8472 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9251 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9853 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`900f0de6`; explore=`a39b3294`; inspirations=`eaff599d`, `abbe9ffa`

## Why this mutation
The previous mechanism suffered from high turnover and style correlation due to reliance on raw 20-day returns and static liquidity metrics. I have replaced the momentum component with a beta-residualized trend signal and introduced non-linear scaling for liquidity to capture regime-dependent mean reversion, balancing responsiveness with factor stability.

## Insights used
- [strategy_mutation] (beneficial) (medium): The momentum component uses a raw 20-day return. The cross-section is correlated with styles (style_max_corr=0.762). Incorporate a beta-residual version using REGBETA to reduce market style dependency.
- [strategy_mutation] (beneficial) (medium): Amihud liquidity (micro_signal) is a strong candidate for expansion. Replace constant 1e-6 with a rolling median value to better normalize turnover shocks across different liquidity regimes.

## Concrete changes from the parent
1. **Beta-residualized momentum construction; replaced raw 20-day return with the residual of a 20-day rolling REGBETA against market returns.** — Residualizing against the market return isolates idiosyncratic price momentum, reducing style correlation with the broader market index and improving the independence of the alpha factor.
2. **Dynamic liquidity normalization for Amihud illiquidity; replaced the static denominator (1e-6) with a rolling 60-day median value.** — Using a rolling median denominator makes the illiquidity signal adaptive to cross-sectional shifts in market liquidity, preventing static thresholds from causing noise in different volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3e3ab1af` | 12 | evolved | +2.0095 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `900f0de6` | 5 | evolved | +2.6703 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/900f0de6.py
+++ child/3e3ab1af.py
@@ -1,38 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD, EMA, TS_MEAN
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant series to perform cross-sectional calculations per index-secid
-    h = panel['high'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstack primitive series to cross-sectional frames
+    adj_c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid').replace(0, np.nan)
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, np.nan)
 
-    # 1. Structural Momentum Signal using recency to high prices
-    # IMAX counts days since the high, normalized to [0,1] for cross-sectional ranking
-    # 30-day window keeps it responsive to medium-term price trends
-    trend = IMAX(h, 30) / 30.0
+    # 1. Beta-Residualized Momentum: Isolate idiosyncratic price trends
+    # Using 20-day window to capture short-term microstructure-driven trends while removing beta index exposure
+    ret = adj_c.pct_change()
+    beta = REGBETA(ret, mkt_ret, 20)
+    beta_residual = ret - beta.shift(1) * mkt_ret
+    mom = beta_residual.rolling(20).sum()
 
-    # 2. Microstructure Signal: VWAP/Close ratio captures intraday execution inefficiency
-    # This deviation proxy helps identify stocks undergoing accumulation or distribution
-    pressure = (vw / c.replace(0.0, np.nan)) - 1.0
+    # 2. Dynamic Amihud Illiquidity: Adaptive liquidity shock detection
+    # Dividing by 60-day rolling median value provides a normalized shock signal
+    illiquidity = abs(ret) / (val + 1e-6)
+    med_illiquidity = illiquidity.rolling(60).median()
+    micro_signal = -RANK(illiquidity / (med_illiquidity + 1e-9))
 
-    # 3. Liquidity Conviction: Abnormal volume identifies high-conviction moves
-    # We weight the signal by how much volume deviates from its 60-day norm
-    v_conv = vol / TS_MEAN(vol, 60).replace(0.0, np.nan)
+    # 3. Sentiment: Z-scored overnight gap
+    # Captures mean-reversion potential in overnight volatility
+    gap = (o / c.shift(1)) - 1.0
+    sentiment = ZSCORE(gap)
 
-    # 4. Volatility Normalization: Inverse 20-day volatility scaling
-    # This dampens the signal intensity for inherently high-vol (noisy) stocks
-    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    # 4. Composite signal construction
+    # Additive signal construction maintains sensitivity to all three components
+    raw_signal = micro_signal + sentiment + RANK(mom)
 
-    # 5. Composite Alpha Construction
-    # Combine trend and microstructure signals, scaled by liquidity and risk-normalization
-    raw_signal = (RANK(trend) - RANK(pressure)) * RANK(v_conv) * RANK(vol_norm)
-
-    # 6. Apply temporal smoothing to improve stationarity and reduce turnover costs
-    # Increased EMA window to 40 days to reduce signal churn as suggested by lineage insights
-    # This directly addresses the high turnover regularizer penalty
-    return EMA(raw_signal, 40)+    # 5. Decay smoothing for turnover management
+    # Using 10-day DECAYLINEAR to balance turnover penalty with signal decay horizon
+    return DECAYLINEAR(raw_signal, 10)
```

