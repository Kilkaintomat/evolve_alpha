# Фактор `502fffb4` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market data extracted for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Trend Momentum: 240-day decay for stable, institutional-grade persistence
    # Using volume-conviction to capture the strength behind price movements
    vol_conviction = EMA(vol, 240) / (TS_MEAN(vol, 240) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 240)

    # 2. Intraday Pressure: VWAP-to-Close capture of institutional accumulation/distribution
    # This replaces the noisy overnight gap signal to improve signal-to-noise ratio
    intraday_pressure = (close / (vwap + 1e-9) - 1.0)

    # 3. Amihud-weighted Microstructure: Liquidity-adjusted reversion signal
    # Amihud penalizes price noise in low-liquidity stocks to prevent turnover-bloated short entries
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = -1.0 * intraday_pressure * RANK(amihud)

    # 4. Volatility Gate: Parkinson dampener tuned to suppress high-noise regimes
    # Exponent 0.5 balances signal capacity and volatility noise management
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.5))

    # 5. Macro-Regime Conditioning: USD-trend sensitivity filter
    # Dynamically scales signal weights based on macro-environment instability
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 6. Signal Synthesis: Combined components with lower-churn weights
    # Emphasizing trend (0.6) and pressure (0.4) reduces excessive signal churn 
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # Final output as RANK to support B2 projection and beta-neutral book construction
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0366 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2705 | она же до штрафа за оборот |
| `rank_ic` | +0.0337 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8165 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1878 | RankICIR на окне допуска |
| `sharpe_val` | -0.2879 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1529 | Calmar там же |
| `mdd_val` | +0.3554 | максимальная просадка там же |
| `b2_sharpe` | +0.3501 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0534 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0876 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +93.5922 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7008 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6466 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`17228ac6`; inspirations=`63e90003`, `aa5e0641`

## Why this mutation
The current strategy suffers from excessive churning and high style correlation. By replacing the noisy overnight gap with an intraday-only volume-weighted price pressure signal and lengthening the trend decay, I expect to drastically reduce signal turnover and improve Martin recency, while creating a unique alpha source that reduces style overlap.

## Insights used
- strategy_mutation[beneficial][high]: High signal turnover (128.7) and low autocorrelation (0.55) indicate excessive churning.
- style_diversification[beneficial][medium]: The factor has style_max_corr of 0.744, suggesting significant overlap with existing momentum/reversion archetypes.
- signal_refinement[beneficial][medium]: The gap_signal (open/close) is noisy and contributes to high turnover.

## Concrete changes from the parent
1. **Replaced the volatile overnight gap signal with an intraday price-volume pressure component.** — Overnight signals are notorious for being noisy and contributing to high factor churn. Intraday pressure (VWAP-normalized divergence) captures institutional flow persistence more reliably, which should stabilize the signal and improve turnover metrics.
2. **Increased the trend component decay from 180 to 240 days.** — By lengthening the lookback window, we shift the strategy focus toward more persistent, structural trend momentum, effectively lowering the signal's sensitivity to transient daily noise and aligning it closer to the desired 10x turnover regularizer range.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `502fffb4` | 35 | evolved | +1.0366 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a1ae36e8` | 10 | evolved | +1.2884 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `766924ba` | 9 | evolved | +0.9972 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b641fbef` | 8 | evolved | +0.4969 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2c5f967` | 7 | evolved | +1.7038 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `19095e48` | 6 | evolved | +1.3213 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a1ae36e8.py
+++ child/502fffb4.py
@@ -1,40 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, CORR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Core market data extracted for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Volatility-normalized VWAP-close divergence
-    # Parkinson range volatility adapts to intraday noise, preventing signal outliers
-    log_range = np.log(high / (low + 1e-9))
-    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
-    pressure = -(c - vwap) / (c * (parkinson_vol + 1e-9))
+    # 1. Structural Trend Momentum: 240-day decay for stable, institutional-grade persistence
+    # Using volume-conviction to capture the strength behind price movements
+    vol_conviction = EMA(vol, 240) / (TS_MEAN(vol, 240) + 1e-9)
+    trend = DECAYLINEAR(ret * vol_conviction, 240)
 
-    # 2. Liquidity-Sensitive Trend: Correlation of return and volume
-    # Measures conviction-based institutional flow persistence
-    conviction = CORR(ret, vol, 40)
+    # 2. Intraday Pressure: VWAP-to-Close capture of institutional accumulation/distribution
+    # This replaces the noisy overnight gap signal to improve signal-to-noise ratio
+    intraday_pressure = (close / (vwap + 1e-9) - 1.0)
 
-    # 3. Macro-Regime Gate: Market trend volatility adaptation
-    # Uses the standard deviation of market returns to dampen signals in volatile/unstable regimes
-    mkt_vol = mkt_ret.rolling(60).std()
-    regime_gate = 1.0 / (1.0 + mkt_vol)
+    # 3. Amihud-weighted Microstructure: Liquidity-adjusted reversion signal
+    # Amihud penalizes price noise in low-liquidity stocks to prevent turnover-bloated short entries
+    amihud = ret.abs() / (turnover + 1e-9)
+    micro_reversion = -1.0 * intraday_pressure * RANK(amihud)
 
-    # 4. Composite Alpha Generation
-    # Combining pressure and conviction creates a multi-layered signal that is less prone to style replication
-    raw_signal = (RANK(pressure) + RANK(conviction)) * regime_gate
+    # 4. Volatility Gate: Parkinson dampener tuned to suppress high-noise regimes
+    # Exponent 0.5 balances signal capacity and volatility noise management
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
+    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.5))
 
-    # 5. Signal Smoothing
-    # Targeted smoothing reduces signal churn to align with turnover regularizer
-    smoothed = EMA(raw_signal, 60)
+    # 5. Macro-Regime Conditioning: USD-trend sensitivity filter
+    # Dynamically scales signal weights based on macro-environment instability
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())
 
-    # Return ZSCORE to ensure a stationarized cross-sectional distribution for the B2 projection
-    return ZSCORE(smoothed)+    # 6. Signal Synthesis: Combined components with lower-churn weights
+    # Emphasizing trend (0.6) and pressure (0.4) reduces excessive signal churn 
+    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(micro_reversion)) * vol_gate * macro_gate
+
+    # Final output as RANK to support B2 projection and beta-neutral book construction
+    return RANK(raw_signal)
```

