# Фактор `eb086e5c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Kept 120-day beta window as it showed robust regime sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud proxy for price impact
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Microstructure & Lead-Lag Components
    # New mechanism: volume-price correlation to identify conviction 
    # New mechanism: lead-lag correlation to capture market information diffusion
    vol_price_corr = TS_CORR(ret, volume, 20)
    mkt_lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    
    # 4. Volatility Dampening
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Integrate Mechanisms: Combine residual momentum with microstructure indicators
    # Multiplicative interaction dampens weak or high-volatility signals
    raw_signal = resid_ret * (1 + vol_price_corr) * (1 + mkt_lead_lag) * np.log(amihud + 1.0) * vol_dampener
    
    # 6. Smoothing: Reduced EMA span to 30 for better recency-adjusted performance
    # Shorter span addresses excessive autocorrelation (0.965) and improves signal turnover
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Return RANK ensures stationarity across the 50-stock cross-section
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3776 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5296 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7069 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1273 | RankICIR на окне допуска |
| `sharpe_val` | +0.8721 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9996 | Calmar там же |
| `mdd_val` | +0.3726 | максимальная просадка там же |
| `b2_sharpe` | +2.4023 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5168 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0744 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.7938 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9167 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`a0fe1db4`; explore=`76236a91`; inspirations=`0e39c4f6`, `92e952aa`

## Why this mutation
This mutation targets the excessive signal autocorrelation (0.965) and negative martin_recency (-0.499) observed in Parent 2. By incorporating a volume-price correlation component to diversify the mechanism and shortening the EMA span to increase sensitivity to recent information, we aim to improve recency-weighted returns and break style correlation crowding.

## Insights used
- High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- Style_max_corr (0.732) is high, indicating proximity to existing momentum/liquidity factors; incorporate cross-sectional volume-price correlation (e.g., CORR(ret, volume, 20)) to diversify the mechanism.
- Introduce a lead-lag mechanism by incorporating lagged market moves: CORR(ret, mkt_ret.shift(1), 20) as an additional component to the raw signal to exploit structural information diffusion.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 30 bars to increase signal responsiveness and capture sharper regime transitions.** — High autocorrelation indicates the signal is too slow. Reducing the span targets the identified bottleneck in recency-based metrics like martin_recency.
2. **Added a volume-price correlation component (CORR(ret, volume, 20)) and a market lead-lag component (CORR(ret, mkt_ret.shift(1), 20)) to the raw signal composite.** — These additions diversify the factor from a simple momentum/liquidity strategy toward microstructure-based information diffusion, addressing style correlation crowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eb086e5c` | 15 | evolved | +1.3776 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a0fe1db4` | 5 | evolved | +1.9961 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5537adcb` | 4 | evolved | +0.7343 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a0fe1db4.py
+++ child/eb086e5c.py
@@ -1,33 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_SUM, SHIFT, EMA, ZSCORE, TS_CORR, REGBETA
-from seed_pools.ops import GREATER
+from helper import RANK, EMA, REGBETA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core datasets for wide vectorized operations
-    v = panel['volume'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unpack primitives for daily processing
     ret = panel['ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # 1. Volume RSI Component (short-term conviction proxy)
-    # Captures imbalance in trading volume intensity over 20 bars
-    dv = v - SHIFT(v, 1)
-    vol_rsi = (TS_SUM(GREATER(dv, 0.0), 20) - TS_SUM(GREATER(-dv, 0.0), 20)) / (TS_SUM(dv.abs(), 20) + 1e-12)
+    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
+    # Kept 120-day beta window as it showed robust regime sensitivity
+    beta = REGBETA(ret, mkt_ret, 120)
+    resid_ret = ret - beta.shift(1) * mkt_ret
     
-    # 2. Price-Volume Trend (long-term microstructure conviction)
-    # Measures alignment between price performance and trading activity
-    pv_corr = TS_CORR(ret, v, 60)
+    # 2. Liquidity Risk: Amihud proxy for price impact
+    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
     
-    # 3. Macro-Beta Residualization (structural anchor)
-    # Removes Brent-beta sensitivity to focus on idiosyncratic market-agnostic skill
-    beta_brent = REGBETA(ret, brent.pct_change(1), 60)
-    residual_alpha = (vol_rsi + pv_corr) - (beta_brent.shift(1) * brent.pct_change(1))
+    # 3. Microstructure & Lead-Lag Components
+    # New mechanism: volume-price correlation to identify conviction 
+    # New mechanism: lead-lag correlation to capture market information diffusion
+    vol_price_corr = TS_CORR(ret, volume, 20)
+    mkt_lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
     
-    # 4. Smoothing to enforce lower turnover and higher rank autocorrelation
-    # EMA 60 stabilizes the signal significantly, reducing the turnover regularizer
-    smoothed_alpha = EMA(residual_alpha, 60)
+    # 4. Volatility Dampening
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson_vol)
     
-    # 5. Cross-sectional normalization for portfolio consistency
-    return ZSCORE(smoothed_alpha)+    # 5. Integrate Mechanisms: Combine residual momentum with microstructure indicators
+    # Multiplicative interaction dampens weak or high-volatility signals
+    raw_signal = resid_ret * (1 + vol_price_corr) * (1 + mkt_lead_lag) * np.log(amihud + 1.0) * vol_dampener
+    
+    # 6. Smoothing: Reduced EMA span to 30 for better recency-adjusted performance
+    # Shorter span addresses excessive autocorrelation (0.965) and improves signal turnover
+    smoothed_signal = EMA(raw_signal, span=30)
+    
+    # Return RANK ensures stationarity across the 50-stock cross-section
+    return RANK(smoothed_signal)
```

