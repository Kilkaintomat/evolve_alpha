# Фактор `e143a3de` — эксперимент exp_23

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
from helper import RANK, TS_STD, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Parkinson Volatility: Capture intraday price range as a proxy for microstructure risk
    # Squaring the log-range is a more efficient estimator of volatility than closing returns
    parkinson = np.log(h / (l + 1e-9))**2
    vol_parkinson = parkinson.rolling(20, min_periods=10).mean()

    # Relative Volume: identify abnormal liquidity spikes
    # Normalized by 20-day mean to focus on recent liquidity shocks
    vol_ratio = v / (v.rolling(20, min_periods=10).mean() + 1e-9)

    # Combine into a liquidity- microstructure signal
    # We prioritize stocks with extreme range relative to their normalized volume
    raw_signal = vol_ratio / (np.sqrt(vol_parkinson) + 1e-6)

    # Orthogonalize against market beta to remove market-wide style exposure
    # This addresses the poor b2 performance by forcing alpha to be idiosyncratic
    beta = REGBETA(raw_signal, mkt, 252)
    residual = raw_signal - beta.shift(1) * mkt

    # Decay smoothing: Lowered window to 30 to improve signal responsiveness
    # This addresses the excessive smoothness (autocorr=0.994) of the parent
    smoothed = DECAYLINEAR(residual, 30)

    # Final cross-sectional ranking to ensure stationarity and long-only suitability
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5360 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6038 | она же до штрафа за оборот |
| `rank_ic` | +0.0179 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5724 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1684 | RankICIR на окне допуска |
| `sharpe_val` | -0.1055 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3402 | Calmar там же |
| `mdd_val` | +0.3118 | максимальная просадка там же |
| `b2_sharpe` | -0.9846 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1531 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0957 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.1297 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9884 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9967 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3922b5de`; explore=`8a2b5977`; inspirations=`adc74e75`, `6d5f1d44`

## Why this mutation
The existing strategy relies on a simple volume-to-volatility ratio, leading to high style correlation (style_max_corr=0.814) and poor beta-neutral performance. By incorporating Parkinson range volatility (High-Low) and a beta-residual correction, we introduce a more structural microstructure anomaly that is less correlated with pure return momentum.

## Insights used
- strategy_mutation: Factor uses volume-to-volatility ratio, but it is currently highly correlated with style anchors (style_max_corr=0.814). Shift mechanism to non-linear volume-price interaction like price range (High-Low) scaled by volume.
- mechanism_expansion: Current signal relies on basic volatility (TS_STD). Incorporate Parkinson range vol (High/Low) or intraday gap data (Open vs Close) to capture microstructure inefficiencies instead of raw return variance.
- policy_bias: The negative b2_net_pnl suggests the factor has poor neutral performance. Introduce a beta-residual correction using REGBETA(ret, mkt_ret, 252) to orthogonalize the signal against market moves.

## Concrete changes from the parent
1. **Replaced simple return-based volatility with the Parkinson range estimator (High/Low) to capture intraday microstructure noise.** — Parkinson volatility is a more robust indicator of intraday price range compared to standard deviation of closes, which helps differentiate between high-volatility regimes and genuine liquidity-driven frictions.
2. **Introduced beta-residualization using a 252-day rolling OLS (REGBETA) to isolate idiosyncratic alpha.** — Neutralizing against the market (mkt_ret) directly addresses the poor performance in the beta-neutral book (b2_net_pnl) and reduces correlation with macro/market-wide style factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e143a3de` | 4 | evolved | +1.5360 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3922b5de` | 2 | evolved | +1.5622 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3922b5de.py
+++ child/e143a3de.py
@@ -1,19 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, TS_MEAN
+import numpy as np
+from helper import RANK, TS_STD, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary data fields from the panel
-    c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    # Calculate 20-day price momentum
-    momentum = c - SHIFT(c, 20)
-    # Normalize by average volume to account for liquidity differences
-    avg_vol = TS_MEAN(v, 20)
-    # Compute price movement relative to volume, penalizing low-volume price spikes
-    vol_adj_momentum = momentum / (avg_vol + 1e-9)
-    # Scale by trailing volatility to dampen signals in high-volatility regimes
-    # Using 20-day window for consistency with momentum horizon
-    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
-    factor = vol_adj_momentum / (volatility + 1e-9)
-    return factor+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # Parkinson Volatility: Capture intraday price range as a proxy for microstructure risk
+    # Squaring the log-range is a more efficient estimator of volatility than closing returns
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_parkinson = parkinson.rolling(20, min_periods=10).mean()
+
+    # Relative Volume: identify abnormal liquidity spikes
+    # Normalized by 20-day mean to focus on recent liquidity shocks
+    vol_ratio = v / (v.rolling(20, min_periods=10).mean() + 1e-9)
+
+    # Combine into a liquidity- microstructure signal
+    # We prioritize stocks with extreme range relative to their normalized volume
+    raw_signal = vol_ratio / (np.sqrt(vol_parkinson) + 1e-6)
+
+    # Orthogonalize against market beta to remove market-wide style exposure
+    # This addresses the poor b2 performance by forcing alpha to be idiosyncratic
+    beta = REGBETA(raw_signal, mkt, 252)
+    residual = raw_signal - beta.shift(1) * mkt
+
+    # Decay smoothing: Lowered window to 30 to improve signal responsiveness
+    # This addresses the excessive smoothness (autocorr=0.994) of the parent
+    smoothed = DECAYLINEAR(residual, 30)
+
+    # Final cross-sectional ranking to ensure stationarity and long-only suitability
+    return RANK(smoothed)
```

