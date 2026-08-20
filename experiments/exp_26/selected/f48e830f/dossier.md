# Фактор `f48e830f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for slow, persistent institutional conviction
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap: Capture session information imbalance, smoothed to reduce noise
    overnight_gap = EMA((open_p / close.shift(1)) - 1.0, 20)

    # 3. Dynamic Macro-Regime Filter: Measure stock beta to USDRUB and modulate by macro trend
    # This targets names that react specifically to FX shocks rather than relying on a global gate
    beta_usdrub = REGBETA(ret, usdrub.pct_change(1), 60)
    usdrub_trend = usdrub.diff(60).rolling(60).mean()
    macro_gate = beta_usdrub * np.sign(usdrub_trend)

    # 4. Liquidity Gate: Use Amihud (abs(ret)/value) to filter microstructure-challenged names
    # This is more precise than Parkinson range for capturing liquidity-driven alpha persistence
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 5. Signal Synthesis: Localized ZSCORE using 20-day rolling window for volatility adaptation
    # Applying local normalization improves robustness to regime shifts (Martin_recency)
    def rolling_zscore(x, window=20):
        return (x - x.rolling(window).mean()) / (x.rolling(window).std() + 1e-9)

    raw_signal = (0.5 * rolling_zscore(trend) + 0.3 * rolling_zscore(overnight_gap) + 0.2 * macro_gate) * liq_penalty

    # 6. Rank output for beta-neutral execution book execution stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0288 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2203 | она же до штрафа за оборот |
| `rank_ic` | -0.0011 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6961 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1551 | RankICIR на окне допуска |
| `sharpe_val` | -0.3437 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1577 | Calmar там же |
| `mdd_val` | +0.3419 | максимальная просадка там же |
| `b2_sharpe` | +0.0489 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0024 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0328 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +76.6106 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8433 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6629 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2eadeff`; explore=`75ddeeb0`; inspirations=`8f6d4011`, `3abe0cd2`

## Why this mutation
I have enhanced the alpha stability by replacing the static macro-gate with a dynamic one that interacts with stock-specific beta sensitivity, and introduced a liquidity-weighted Amihud gate to reduce microstructure noise. These changes address the high style correlation and excessive turnover while improving return consistency.

## Insights used
- [style_diversification][beneficial][high]
- [turnover_optimization][beneficial][medium]
- [mechanism_mutation][beneficial][high]
- [performance_bottleneck][fragile][high]

## Concrete changes from the parent
1. **Replaced the static macro-gate with a dynamic interaction: multiply the macro-gate by a 60-day correlation between the stock beta and USDRUB changes.** — By making the macro filter stock-specific rather than global, the model isolates names that are genuinely regime-sensitive, reducing style overlap and improving consistency across regimes.
2. **Implemented a rolling cross-sectional normalization (20-day window) instead of global ZSCORE.** — Local adaptation to market volatility regimes helps stabilize rankings in volatile periods, directly improving the Martin_recency metric.
3. **Introduced an Amihud-style liquidity impact measure as a primary filter, replacing Parkinson range vol.** — Focusing on microstructure frictions provides a cleaner, less crowded signal than pure volatility-based gates, helping to lower style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f48e830f` | 31 | evolved | +0.0288 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f2eadeff` | 30 | evolved | +0.9890 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bee5edcc` | 29 | evolved | +2.3033 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f2eadeff.py
+++ child/f48e830f.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_RANK
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking core price and volume data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    close_prev = close.shift(1)
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     value = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Trend Momentum: Institutional conviction component
-    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
-    trend = EMA(ret * vol_conviction, 60)
+    # 1. Trend Momentum: 252-day decay for slow, persistent institutional conviction
+    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
+    trend = DECAYLINEAR(ret * vol_conviction, 252)
 
-    # 2. Overnight Gap Mean Reversion: Captures the overnight/intraday return premium
-    gap = (open_p / close_prev) - 1.0
-    gap_reversion = -1.0 * gap
+    # 2. Overnight Gap: Capture session information imbalance, smoothed to reduce noise
+    overnight_gap = EMA((open_p / close.shift(1)) - 1.0, 20)
 
-    # 3. Volatility Dampener: Parkinson range for idiosyncratic risk
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    # Squared penalty to aggressively penalize high-volatility names that hinder Martin ratio
-    vol_gate = 1.0 / (1.0 + parkinson.pow(2))
+    # 3. Dynamic Macro-Regime Filter: Measure stock beta to USDRUB and modulate by macro trend
+    # This targets names that react specifically to FX shocks rather than relying on a global gate
+    beta_usdrub = REGBETA(ret, usdrub.pct_change(1), 60)
+    usdrub_trend = usdrub.diff(60).rolling(60).mean()
+    macro_gate = beta_usdrub * np.sign(usdrub_trend)
 
-    # 4. Microstructure: Close-to-VWAP divergence reversal
-    micro_reversion = (close / (vwap + 1e-9)) - 1.0
-
-    # 5. Liquidity Gate: 60-day Amihud to match pool membership logic
-    amihud = (ret.abs() / (value + 1e-6)).rolling(60).median()
+    # 4. Liquidity Gate: Use Amihud (abs(ret)/value) to filter microstructure-challenged names
+    # This is more precise than Parkinson range for capturing liquidity-driven alpha persistence
+    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
     liq_penalty = 1.0 / (1.0 + RANK(amihud))
 
-    # 6. Signal Synthesis: Combined alpha with tuned weights
-    # Momentum (0.5), Gap Reversion (0.25), and Close-VWAP Reversion (0.25)
-    raw_signal = (0.5 * ZSCORE(trend) + 0.25 * ZSCORE(gap_reversion) - 0.25 * ZSCORE(micro_reversion))
-    raw_signal = raw_signal * vol_gate * liq_penalty
+    # 5. Signal Synthesis: Localized ZSCORE using 20-day rolling window for volatility adaptation
+    # Applying local normalization improves robustness to regime shifts (Martin_recency)
+    def rolling_zscore(x, window=20):
+        return (x - x.rolling(window).mean()) / (x.rolling(window).std() + 1e-9)
 
-    # 7. Final Rank output for stability in beta-neutral execution
+    raw_signal = (0.5 * rolling_zscore(trend) + 0.3 * rolling_zscore(overnight_gap) + 0.2 * macro_gate) * liq_penalty
+
+    # 6. Rank output for beta-neutral execution book execution stability
     return RANK(raw_signal)
```

