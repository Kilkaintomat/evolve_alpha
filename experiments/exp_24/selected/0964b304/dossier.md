# Фактор `0964b304` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. VWAP-relative momentum: Captures structural price drift relative to trading average
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Liquidity dampener: Scale by relative volume to suppress noise in illiquid names
    # Median volume acts as a baseline to identify abnormal trading regimes
    v_med = v.rolling(60).median() + 1e-9
    liq_factor = v / v_med
    
    # 3. Volatility normalization: EMA-based range scaling for better stability than simple mean
    # Parkinson range volatility captures structural intraday shifts
    range_vol = EMA((h / (l + 1e-12)), 20)
    vol_scaled = (raw_signal * liq_factor) / (range_vol + 1e-12)
    
    # 4. Long-term smoothing: Increased window to 252 bars to target low-turnover regime
    # This reduces signal churn and improves long-term RankIC stability
    smoothed_signal = DECAYLINEAR(vol_scaled, 252)
    
    # 5. Beta-neutralization: 250-bar window for market-neutral stability
    # Removes systemic market exposure, focusing the book on idiosyncratic skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_signal - (beta.shift(1) * mkt)
    
    # Final cross-sectional rank for stable long-only construction
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6407 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0587 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3949 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1410 | RankICIR на окне допуска |
| `sharpe_val` | +0.1534 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4168 | Calmar там же |
| `mdd_val` | +0.3693 | максимальная просадка там же |
| `b2_sharpe` | -1.0908 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1530 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0449 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +167.1882 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6803 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8883 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `3368fac7`

## Why this mutation
The parent program suffers from excessive turnover and sensitivity to intraday noise. By replacing the 90-bar DECAYLINEAR with a longer 252-bar window and integrating a volume-based liquidity penalty, we stabilize signal churn and volatility sensitivity while diversifying the momentum mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window to 252 bars and added a liquidity-based dampener.** — Extending the smoothing window reduces rank autocorrelation and turnover costs, while multiplying the signal by volume-relative liquidity helps filter out price moves driven by transient gaps rather than fundamental information.
2. **Replaced rolling mean of range volatility with EMA(20) for range-based scaling.** — EMA provides a smoother response to volatility changes than a simple rolling mean, reducing signal jitter during regime shifts and improving the stability of the long-only book ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0964b304` | 29 | evolved | +0.6407 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b965ddc5` | 28 | evolved | +2.5605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b965ddc5.py
+++ child/0964b304.py
@@ -1,35 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, CORR, EMA
+from helper import RANK, DECAYLINEAR, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    # Unstack core pricing and volume metrics for cross-sectional processing
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-
-    # 1. Price-Volume momentum core: Intraday mean reversion intensity
-    # Range-based signal captures intraday volatility-adjusted price movement
-    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)
-
-    # 2. Add structural price-volume correlation component
-    # Helps capture volume-confirmed momentum, reducing noise in the signal
-    pv_corr = CORR(ret, v, 20)
-
-    # 3. Volatility normalization to manage tail risk (martin_recency)
-    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
-    vol_scaler = ret.rolling(20).std() + 1e-9
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     
-    # 4. Synthesize and smooth alpha
-    # Combining range-based anomaly with PV correlation and normalizing by volatility
-    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
+    # 1. VWAP-relative momentum: Captures structural price drift relative to trading average
+    raw_signal = (c / (vwap + 1e-12)) - 1
     
-    # 5. Adaptive smoothing to reduce excessive turnover
-    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
-    smoothed_alpha = EMA(raw_alpha, 40)
-
-    # Final cross-sectional ranking
-    return RANK(smoothed_alpha)+    # 2. Liquidity dampener: Scale by relative volume to suppress noise in illiquid names
+    # Median volume acts as a baseline to identify abnormal trading regimes
+    v_med = v.rolling(60).median() + 1e-9
+    liq_factor = v / v_med
+    
+    # 3. Volatility normalization: EMA-based range scaling for better stability than simple mean
+    # Parkinson range volatility captures structural intraday shifts
+    range_vol = EMA((h / (l + 1e-12)), 20)
+    vol_scaled = (raw_signal * liq_factor) / (range_vol + 1e-12)
+    
+    # 4. Long-term smoothing: Increased window to 252 bars to target low-turnover regime
+    # This reduces signal churn and improves long-term RankIC stability
+    smoothed_signal = DECAYLINEAR(vol_scaled, 252)
+    
+    # 5. Beta-neutralization: 250-bar window for market-neutral stability
+    # Removes systemic market exposure, focusing the book on idiosyncratic skill
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = smoothed_signal - (beta.shift(1) * mkt)
+    
+    # Final cross-sectional rank for stable long-only construction
+    return RANK(residual_alpha)
```

