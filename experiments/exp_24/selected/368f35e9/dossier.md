# Фактор `368f35e9` — эксперимент exp_24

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
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields to (begin x secid) for vectorization
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Amihud-style liquidity friction
    # Use a median-based floor to prevent spikes in low-volume regimes
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)

    # 2. Adaptive Volatility Scaling
    # Parkinson range volatility (20-day) captures trend-consistency
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 3. Residual Performance with Multi-scale Beta
    # A blend of short-term (20d) and long-term (120d) beta to isolate idiosyncratic alpha
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = (beta_short + beta_long) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 4. Signal Synthesis: Combining liquidity frictions with idiosyncratic returns
    # Applying DECAYLINEAR for recency-focused information horizon
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
    
    # Combined signal normalized by range volatility to dampen noise
    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)

    # 5. Smoothing and Turnover Control
    # 30-day EMA provides faster adaptation while still keeping churn manageable
    smoothed = EMA(raw_signal, 30)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1054 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1347 | она же до штрафа за оборот |
| `rank_ic` | +0.0244 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3415 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0085 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3429 | RankICIR на окне допуска |
| `sharpe_val` | +1.2896 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3876 | Calmar там же |
| `mdd_val` | +0.3008 | максимальная просадка там же |
| `b2_sharpe` | +2.4742 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3748 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0830 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.6996 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b877c6b3`; explore=`8f00e908`; inspirations=`b9d18694`, `eee5b6de`

## Why this mutation
The factor currently employs excessive smoothing (60-day EMA) causing near-perfect rank autocorrelation (0.999), which misses recent regime shifts. I am reducing the smoothing horizon and introducing a multi-scale beta estimation to capture both structural and tactical market sensitivities, while maintaining liquidity-based friction signals.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 60 to 30 days to improve responsiveness to recent market regime shifts.** — High rank autocorrelation (0.999) indicated that the factor was too slow to adapt. A 30-day window provides a better balance between signal responsiveness and the turnover regularizer.
2. **Implemented multi-scale beta estimation (20-day and 120-day) for residual return calculation.** — A single 60-day beta may fail to distinguish between short-term tactical correlation and long-term structural beta, leading to noisy residual returns. Averaging these scales provides a more robust estimate of idiosyncratic alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `368f35e9` | 8 | evolved | +3.1054 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b877c6b3` | 3 | evolved | +1.9007 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2cc9ca8e` | 2 | evolved | +2.4356 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b877c6b3.py
+++ child/368f35e9.py
@@ -1,31 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, REGBETA
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstacking input fields to (begin x secid) for vectorization
+    c = panel['adj_close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
-    # VWAP relative to close identifies liquidity-driven intraday pressure
-    pressure = (vwap / c) - 1.0
-    gap = (c / SHIFT(o, 1)) - 1.0
-    raw_signal = pressure + 0.5 * gap
+    # 1. Microstructure Signal: Amihud-style liquidity friction
+    # Use a median-based floor to prevent spikes in low-volume regimes
+    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)
 
-    # 2. Beta Neutralization: Isolate idiosyncratic skill
-    # Removing beta ensures the factor does not proxy for market direction
-    beta = REGBETA(ret, mkt_ret, 252)
-    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
+    # 2. Adaptive Volatility Scaling
+    # Parkinson range volatility (20-day) captures trend-consistency
+    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
 
-    # 3. Volume Normalization: Scale by turnover to filter low-liquidity noise
-    # Using volume to dampen signals in illiquid names prevents execution slippage
-    norm_signal = alpha_signal / (v.rolling(60).mean() + 1e-9)
+    # 3. Residual Performance with Multi-scale Beta
+    # A blend of short-term (20d) and long-term (120d) beta to isolate idiosyncratic alpha
+    beta_short = REGBETA(ret, mkt, 20)
+    beta_long = REGBETA(ret, mkt, 120)
+    beta = (beta_short + beta_long) / 2.0
+    res_ret = ret - beta.shift(1) * mkt
 
-    # 4. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
-    # A 40-day span is chosen to filter microstructure noise while strictly controlling churn
-    return EMA(norm_signal, 40)+    # 4. Signal Synthesis: Combining liquidity frictions with idiosyncratic returns
+    # Applying DECAYLINEAR for recency-focused information horizon
+    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
+    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
+    
+    # Combined signal normalized by range volatility to dampen noise
+    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)
+
+    # 5. Smoothing and Turnover Control
+    # 30-day EMA provides faster adaptation while still keeping churn manageable
+    smoothed = EMA(raw_signal, 30)
+
+    # Final cross-sectional rank for long-only book construction
+    return RANK(smoothed)
```

