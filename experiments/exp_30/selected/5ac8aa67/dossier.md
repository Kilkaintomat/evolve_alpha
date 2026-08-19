# Фактор `5ac8aa67` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure spread proxy with LOG bound to handle outliers
    # LOG transformation makes the signal stable against extreme volatility days
    spread_proxy = LOG(1.0 + (high / low - 1.0) ** 2)

    # Abnormal volume calculation with LOG to prevent extreme spikes in liquidity
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = LOG(1.0 + volume / (avg_vol + 1e-9))

    # Raw liquidity-driven reversal signal
    raw_signal = -1.0 * spread_proxy * abnormal_vol

    # Beta-neutralize the raw signal by subtracting the market-correlated component
    # REGBETA captures the sensitivity to market returns; subtracting it leaves residual alpha
    beta = REGBETA(raw_signal, mkt_ret, 60)
    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # Use a long-term DECAYLINEAR smoothing (150 bars) to enforce persistence and lower turnover
    # This reduces signal churn, which is critical for long-only books with 3bp costs
    smoothed_signal = DECAYLINEAR(residual_signal, 150)

    # Final cross-sectional normalization to ensure stable ranking across the universe
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7124 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9560 | она же до штрафа за оборот |
| `rank_ic` | +0.0096 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.5972 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1369 | RankICIR на окне допуска |
| `sharpe_val` | +1.2443 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6422 | Calmar там же |
| `mdd_val` | +0.3102 | максимальная просадка там же |
| `b2_sharpe` | -1.2361 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3901 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0435 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +97.4356 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6571 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51d9f814`; explore=`a372184d`; inspirations=`24897946`, `46a6932f`

## Why this mutation
The liquidity-reversal signal is refined by residualizing it against market returns to improve beta-independence and by applying LOG-based bounds to normalize the spread and volume components, which mitigates sensitivity to noise and outliers. This approach directly addresses the identified harmful style crowding and high turnover while preserving the beneficial liquidity-taking mechanism.

## Insights used
- The beta-neutral performance (b2_net_pnl -0.79) is poor, suggesting the liquidity-reversal mechanism is not beta-independent. Residualize the liquidity signal by subtracting its REGBETA with market returns.
- The combination (spread_proxy * abnormal_vol) is likely sensitive to extreme outliers. Apply LOG or WINZORIZE to the spread_proxy before multiplying to improve cross-sectional stability.
- Signal turnover is 557.1, causing a massive turnover_reg of 1.393. The current 20-bar DECAYLINEAR smoothing is insufficient. Increase the smoothing window or apply TS_MEAN to the raw signal to reduce daily churn.

## Concrete changes from the parent
1. **Beta-residualized the raw liquidity signal using REGBETA with IMOEX returns.** — Residualizing the signal removes market-beta exposure, which directly improves the beta-neutral book performance (b2_net_pnl) and helps the factor focus on stock-specific liquidity anomalies.
2. **Applied LOG transformation to the spread proxy and abnormal volume components before multiplication.** — LOG transformation bounds the influence of extreme spikes in spread and turnover, making the cross-sectional ranking more robust and less prone to noise-driven outliers.
3. **Increased the smoothing window for the final signal from 20 to 150 bars using DECAYLINEAR.** — A significantly longer decay window reduces high-frequency noise and stabilizes the ranking, which is essential for lowering signal turnover and managing the turnover_reg penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5ac8aa67` | 4 | evolved | +0.7124 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `51d9f814` | 3 | evolved | +0.4842 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/51d9f814.py
+++ child/5ac8aa67.py
@@ -1,6 +1,6 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN
+from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
@@ -8,24 +8,28 @@
     low = panel['low'].unstack('secid')
     close = panel['close'].unstack('secid')
     volume = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
 
-    # Corwin-Schultz proxy: log ratio of high/low measures microstructure spread
-    # Use a longer window to ensure it captures structural friction rather than noise
-    spread_proxy = (LOG(high / low)) ** 2
+    # Microstructure spread proxy with LOG bound to handle outliers
+    # LOG transformation makes the signal stable against extreme volatility days
+    spread_proxy = LOG(1.0 + (high / low - 1.0) ** 2)
 
-    # Calculate abnormal volume to condition the liquidity friction
-    # Higher-than-average volume during high spread usually indicates significant liquidity-taking
+    # Abnormal volume calculation with LOG to prevent extreme spikes in liquidity
     avg_vol = TS_MEAN(volume, 60)
-    abnormal_vol = volume / (avg_vol + 1e-9)
+    abnormal_vol = LOG(1.0 + volume / (avg_vol + 1e-9))
 
-    # Combine spread and volume to identify liquidity-driven reversal opportunities
-    # We want to bet against stocks with high microstructure noise combined with high relative volume
-    liquidity_reversal = -1.0 * spread_proxy * abnormal_vol
+    # Raw liquidity-driven reversal signal
+    raw_signal = -1.0 * spread_proxy * abnormal_vol
 
-    # Apply DECAYLINEAR to enforce longer-term persistence (90 bars)
-    # This drastically reduces signal churn compared to the 20-bar EMA
-    smoothed_signal = DECAYLINEAR(liquidity_reversal, 90)
+    # Beta-neutralize the raw signal by subtracting the market-correlated component
+    # REGBETA captures the sensitivity to market returns; subtracting it leaves residual alpha
+    beta = REGBETA(raw_signal, mkt_ret, 60)
+    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)
 
-    # Return ZSCORE to provide cross-sectional ranking
-    # ZSCORE ensures that we extract the relative ordinal signal cleanly
+    # Use a long-term DECAYLINEAR smoothing (150 bars) to enforce persistence and lower turnover
+    # This reduces signal churn, which is critical for long-only books with 3bp costs
+    smoothed_signal = DECAYLINEAR(residual_signal, 150)
+
+    # Final cross-sectional normalization to ensure stable ranking across the universe
     return ZSCORE(smoothed_signal)
```

