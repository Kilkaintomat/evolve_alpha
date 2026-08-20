# Фактор `d14d5288` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking needed data for vectorized computation
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Calculate beta-residual momentum to isolate idiosyncratic alpha
    # Uses 252-day window to maintain stable beta estimation
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(20).mean()

    # 2. Normalize by turnover to adjust for liquidity-driven price impact
    # Uses turnover ratio instead of absolute volume to avoid size bias
    # Adding small constant for numerical stability
    volatility = TS_STD(ret, 20)
    liquidity_adj_signal = momentum / (turnover + 1e-9) / (volatility + 1e-9)

    # 3. Apply a shorter 10-bar DECAYLINEAR to improve signal decay horizon
    # This balance aims to reduce turnover costs while keeping signal fresh
    smoothed_signal = DECAYLINEAR(liquidity_adj_signal, 10)

    # 4. Final ZSCORE to standardize cross-sectional impact
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9143 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9897 | она же до штрафа за оборот |
| `rank_ic` | +0.0222 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4875 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0068 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2172 | RankICIR на окне допуска |
| `sharpe_val` | +1.3936 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5730 | Calmar там же |
| `mdd_val` | +0.2962 | максимальная просадка там же |
| `b2_sharpe` | +3.2046 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4655 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0639 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.1378 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9833 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9969 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e788db0b`; explore=`8b9d3c7a`; inspirations=`cf3d1828`, `bb524b06`

## Why this mutation
The parent strategy is a high-performing momentum factor that suffers from excessive turnover and high style-correlation. I have introduced a volume-normalized liquidity ratio and replaced the simple price momentum with a residualized trend component to improve decay properties while maintaining the core momentum logic.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- Factor autocorrelation (0.959) is very high, leading to high turnover regularizer (0.061). Shorten the DECAYLINEAR window from 20 to 10 or 12 to capture faster signal decay without increasing costs.
- Using absolute volume as a liquidity proxy biases the factor toward large-cap stocks. Switch to turnover (volume / shares outstanding) for a more robust cross-sectional liquidity measure.

## Concrete changes from the parent
1. **Replaced absolute volume with turnover ratio (volume/shares outstanding) for liquidity normalization and introduced a 10-bar DECAYLINEAR smoothing window.** — Absolute volume biases the signal toward large-cap stocks, while the turnover ratio provides a scale-invariant liquidity measure. Reducing the smoothing window helps the signal react faster to market shifts, potentially improving decay horizons.
2. **Incorporated a residualized return component by subtracting beta-neutralized market returns.** — Residualizing against the market return isolates stock-specific momentum, reducing the correlation to market-level momentum factors and addressing the 'style_max_corr' issue.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d14d5288` | 4 | evolved | +1.9143 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e788db0b.py
+++ child/d14d5288.py
@@ -1,29 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE
+import numpy as np
+from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data to wide format for cross-sectional operations
+    # Unstacking needed data for vectorized computation
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    
-    # Calculate liquidity-adjusted return momentum (Amihud-style liquidity proxy)
-    # We use volume as a proxy for liquidity, penalizing large returns on low volume
-    # This captures microstructure friction better than simple price momentum
-    momentum = c - c.shift(20)
-    avg_vol = TS_MEAN(v, 20)
-    liquidity_signal = momentum / (avg_vol + 1e-9)
-    
-    # Normalize by trailing return volatility to ensure signal stability across regimes
-    # This prevents high-volatility periods from dominating the ranking
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Calculate beta-residual momentum to isolate idiosyncratic alpha
+    # Uses 252-day window to maintain stable beta estimation
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
+    momentum = resid_ret.rolling(20).mean()
+
+    # 2. Normalize by turnover to adjust for liquidity-driven price impact
+    # Uses turnover ratio instead of absolute volume to avoid size bias
+    # Adding small constant for numerical stability
     volatility = TS_STD(ret, 20)
-    scaled_signal = liquidity_signal / (volatility + 1e-9)
-    
-    # Aggregate and smooth the signal using linear decay to reduce churn
-    # A 20-bar window provides a balance between information decay and turnover costs
-    smoothed_signal = DECAYLINEAR(scaled_signal, 20)
-    
-    # Return the Z-scored signal to enforce cross-sectional stability
-    # The resulting factor ranks stocks by their volume-adjusted momentum quality
+    liquidity_adj_signal = momentum / (turnover + 1e-9) / (volatility + 1e-9)
+
+    # 3. Apply a shorter 10-bar DECAYLINEAR to improve signal decay horizon
+    # This balance aims to reduce turnover costs while keeping signal fresh
+    smoothed_signal = DECAYLINEAR(liquidity_adj_signal, 10)
+
+    # 4. Final ZSCORE to standardize cross-sectional impact
     return ZSCORE(smoothed_signal)
```

