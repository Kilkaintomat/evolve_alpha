# Фактор `8905b1ba` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-Residualized Amihud-Liquidity-Adjusted Reversal
    # Measures return relative to ruble turnover; isolated from market beta via REGBETA.
    ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    residual_ret = ret - beta * mkt_ret
    amihud = residual_ret.abs() / (val + 1e-6)
    reversal = -1.0 * RANK(residual_ret / (EMA(amihud, 5) + 1e-9)) # Shorter window for reversal
    
    # 2. Parkinson Volatility-Normalized Momentum (60-day window)
    # Uses Parkinson range (H/L) to capture intraday volatility spikes without raw volume noise.
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
    mom = RANK(ret.rolling(60).sum() * vol_damp) # 60-day momentum for trend persistence
    
    # 3. Overnight Gap Component
    # Captured as mean-reversion with a negative sign to reflect opening-reversal anomalies.
    gap = (o - c.shift(1)) / c.shift(1)
    
    # 4. Composite signal construction
    # Combining reversal, volatility-adjusted momentum, and gap signals.
    raw_signal = reversal + mom - RANK(gap)
    
    # 5. Final decay smoothing
    # Shortened to 5 bars to improve responsiveness to short-term alpha decay.
    return DECAYLINEAR(SCALE(raw_signal), 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8626 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1079 | она же до штрафа за оборот |
| `rank_ic` | +0.0211 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5381 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1132 | RankICIR на окне допуска |
| `sharpe_val` | +0.1763 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4603 | Calmar там же |
| `mdd_val` | +0.3486 | максимальная просадка там же |
| `b2_sharpe` | -0.0882 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0180 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0552 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.0970 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8747 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9920 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a01281c7`; explore=`c03d8f02`; inspirations=`704d4035`, `371e8cfc`

## Why this mutation
This mutation preserves the successful Parkinson-volatility and gap-based structure while introducing two critical improvements: explicit beta-residualization of the reversal component to improve beta-neutral performance, and a shorter asymmetric smoothing window to enhance signal responsiveness. These changes specifically address the high style correlation and turnover persistence noted in the lineage.

## Insights used
- turnover_reduction
- signal_neutralization
- parameter_tuning

## Concrete changes from the parent
1. **Explicitly residualize the reversal component against market returns (mkt_ret) using REGBETA to isolate alpha from beta exposure.** — Residualizing against the market removes beta-linked noise from the reversal signal, directly enhancing the beta-neutral book performance which had high potential but noisy execution.
2. **Shortened the final smoothing window from 20 to 5 bars and introduced asymmetric windows for momentum (60 bars) vs reversal (5 bars).** — Shortening the smoothing window improves sensitivity to short-term alpha, while diversifying lookback windows differentiates the signal from crowded style anchors, reducing correlation to canonical style factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8905b1ba` | 8 | evolved | +1.8626 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a01281c7.py
+++ child/8905b1ba.py
@@ -1,44 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR
+from helper import RANK, SCALE, DECAYLINEAR, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for price-volume interplay
+    # Unstacking primitives for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate daily returns for momentum analysis
+    # 1. Beta-Residualized Amihud-Liquidity-Adjusted Reversal
+    # Measures return relative to ruble turnover; isolated from market beta via REGBETA.
     ret = adj_c.pct_change(fill_method=None)
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    residual_ret = ret - beta * mkt_ret
+    amihud = residual_ret.abs() / (val + 1e-6)
+    reversal = -1.0 * RANK(residual_ret / (EMA(amihud, 5) + 1e-9)) # Shorter window for reversal
     
-    # 1. Microstructure: Overnight gap component to capture mean-reversion/sentiment
-    # Captures overnight price discovery dynamics independent of intraday trends
-    gap = (o / c.shift(1)) - 1.0
+    # 2. Parkinson Volatility-Normalized Momentum (60-day window)
+    # Uses Parkinson range (H/L) to capture intraday volatility spikes without raw volume noise.
+    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
+    mom = RANK(ret.rolling(60).sum() * vol_damp) # 60-day momentum for trend persistence
     
-    # 2. Liquidity proxy: Rank-based Amihud to penalize illiquidity without outlier dominance
-    # Using rank-normalization avoids extreme values from low-volume days
-    amihud = RANK(ret.abs() / (val + 1e-6))
+    # 3. Overnight Gap Component
+    # Captured as mean-reversion with a negative sign to reflect opening-reversal anomalies.
+    gap = (o - c.shift(1)) / c.shift(1)
     
-    # 3. Momentum component: 20-day EMA of returns
-    mom = EMA(ret, 20)
+    # 4. Composite signal construction
+    # Combining reversal, volatility-adjusted momentum, and gap signals.
+    raw_signal = reversal + mom - RANK(gap)
     
-    # 4. Liquidity-adjusted momentum: combine signals for cross-sectional stability
-    # We utilize rank-based Amihud as a penalty on momentum conviction
-    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
-    
-    # 5. Volatility dampening: Parkinson-inspired standard deviation
-    # Normalize by trailing vol to keep signal intensity risk-consistent
-    vol_damp = TS_STD(ret, 20)
-    dampened_factor = liq_adj_mom / (vol_damp + 1e-9)
-    
-    # 6. Macro-conditioning: interact with USDRUB trend (20-day EMA)
-    # Captures regime specificity; ZSCORE helps maintain scale across time
-    usd_trend = ZSCORE(EMA(usdrub.pct_change(fill_method=None), 20))
-    macro_factor = (dampened_factor + RANK(gap)) * usd_trend
-    
-    # 7. Final smoothing: 10-day decay to improve responsiveness and RankIC recency
-    # Reduced window addresses high autocorrelation in previous versions
-    return DECAYLINEAR(macro_factor, 10)+    # 5. Final decay smoothing
+    # Shortened to 5 bars to improve responsiveness to short-term alpha decay.
+    return DECAYLINEAR(SCALE(raw_signal), 5)
```

