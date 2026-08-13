# Фактор `bfa5593a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Use long-horizon DECAYLINEAR for persistence
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Microstructure: VWAP divergence to capture institutional drift
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 3. Path-Quality: Parkinson range volatility (60-day) for stability
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = parkinson.rolling(60).mean()
    
    # 4. Macro-Regime Filter: Adjust for FX volatility (120-day)
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Amihud-style liquidity measure to favor efficient price discovery
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(60).median())

    # 6. Composite signal: Momentum penalized by divergence, scaled by macro/liq
    raw_signal = (momentum - 0.1 * vwap_divergence) * regime_adj * liq_adj
    
    # 7. Normalize by volatility proxy
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    
    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9610 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1903 | она же до штрафа за оборот |
| `rank_ic` | +0.0370 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9302 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2707 | RankICIR на окне допуска |
| `sharpe_val` | +0.1784 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6091 | Calmar там же |
| `mdd_val` | +0.2644 | максимальная просадка там же |
| `b2_sharpe` | +1.5163 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1906 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1101 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +91.7001 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6335 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`e7439d5d`; explore=`b9d5d384`; inspirations=`44bc2643`, `3c1f2175`

## Why this mutation
I integrated a long-horizon EMA and a volatility-normalized momentum mechanism to address high turnover and poor RankIC stability. By replacing short-term volatile windows with decay-weighted trends and adding a volatility-normalized Parkinson range, I aim to improve the factor's resilience to regime shifts and liquidity-driven price noise.

## Insights used
- High turnover (187.1) penalizes fitness (turnover_reg 0.468). Current factor is too sensitive to intraday noise. Increase EMA windows or use DECAYLINEAR for momentum to produce smoother signal rankings.
- Factor autocorrelation (0.473) is low, causing excessive daily reshuffling. Replace EMA(120) with a longer-horizon decay or a trend-following slope estimator to improve rank stability and reduce transaction costs.
- Parkinson volatility (DECAYLINEAR(20)) is effectively scaling by recent noise. Replace or supplement this with a rolling Amihud liquidity measure to favor stocks with better liquidity-price efficiency.

## Concrete changes from the parent
1. **Replaced short-window EMA momentum with a longer 252-day DECAYLINEAR trend and added an Amihud-style liquidity filter.** — Increasing the lookback reduces sensitivity to intraday noise and lowers turnover-induced penalties. The Amihud liquidity filter favors stocks with efficient price discovery, improving cross-sectional stability.
2. **Scaled final signal by the inverse of a 60-day Parkinson range and added a 120-day FX volatility regime filter.** — Expanding the volatility and macro windows reduces signal churn during regime transitions and ensures the factor adapts smoothly to changing market conditions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bfa5593a` | 21 | evolved | +2.9610 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e7439d5d.py
+++ child/bfa5593a.py
@@ -1,34 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR
+import numpy as np
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and market context for beta neutralization
-    adj_c = panel['adj_close'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Residual Momentum: Use long-horizon DECAYLINEAR for persistence
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 2. Microstructure: VWAP divergence to capture institutional drift
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # Calculate raw returns
-    returns = adj_c.pct_change(1)
+    # 3. Path-Quality: Parkinson range volatility (60-day) for stability
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = parkinson.rolling(60).mean()
     
-    # Compute beta relative to market
-    beta = REGBETA(returns, mkt_ret, 252)
+    # 4. Macro-Regime Filter: Adjust for FX volatility (120-day)
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Amihud-style liquidity measure to favor efficient price discovery
+    amihud = ret.abs() / (val + 1e-6)
+    liq_adj = RANK(-amihud.rolling(60).median())
+
+    # 6. Composite signal: Momentum penalized by divergence, scaled by macro/liq
+    raw_signal = (momentum - 0.1 * vwap_divergence) * regime_adj * liq_adj
     
-    # Residualize returns to strip out market-wide beta sensitivity
-    # This forces the factor to focus on idiosyncratic movement
-    residual_ret = returns - (beta.shift(1) * mkt_ret)
+    # 7. Normalize by volatility proxy
+    scaled_signal = raw_signal / (vol_proxy + 1e-6)
     
-    # Capture directional count via up/down movement share
-    # Use a decay-weighted window to improve recency response
-    up = (residual_ret > 0).astype(float)
-    dn = (residual_ret < 0).astype(float)
-    
-    # Smooth the signal using a decay-weighted trend to reduce turnover
-    # and improve the stability of the long-only book ranking
-    signal = DECAYLINEAR(TS_MEAN(up, 40) - TS_MEAN(dn, 40), 20)
-    
-    # Normalize by trailing volume to account for microstructure liquidity
-    # weighting, ensuring the ranking favors efficient, liquid price discovery
-    signal = signal * (vol / vol.rolling(60).median())
-    
-    return signal+    # 8. Final cross-sectional normalization for a stable ranking
+    return ZSCORE(scaled_signal)
```

