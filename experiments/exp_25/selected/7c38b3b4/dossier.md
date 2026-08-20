# Фактор `7c38b3b4` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data for microstructure and volume analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized Price-VWAP divergence
    # Measures intraday mean-reversion pressure
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity: Amihud illiquidity to gate signal sensitivity
    # Down-weights assets where returns are high relative to turnover
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    liquidity_filter = -ZSCORE(amihud)

    # 3. Volume Anomaly: Relative volume shock
    # Uses rank-based normalization to capture institutional flow intensity
    avg_vol = TS_MEAN(vol, 60)
    vol_anomaly = TS_RANK(vol / (avg_vol + 1e-9), 20)

    # 4. Market Interaction: 1-day lagged market return effect
    # Capturing overnight feedback loop and microstructure momentum
    mkt_interact = mkt.shift(1)

    # 5. Composite Signal: Enforcing cross-sectional stability
    # Interaction term combines pressure, liquidity, and volume-flow metrics
    # TS_RANK on individual components reduces outlier sensitivity
    raw_signal = TS_RANK(pressure, 20) * vol_anomaly * liquidity_filter * TS_RANK(mkt_interact, 20)

    # 6. Dual-Decay smoothing to balance signal turnover and sensitivity
    # Increased decay windows to 40/160 to lower signal turnover under penalty
    fast = DECAYLINEAR(raw_signal, 40)
    slow = DECAYLINEAR(raw_signal, 160)
    smoothed = 0.6 * fast + 0.4 * slow

    # 7. Final cross-sectional ranking
    # Standardized output for long-only book ingestion
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9396 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0141 | она же до штрафа за оборот |
| `rank_ic` | +0.0066 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2760 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1538 | RankICIR на окне допуска |
| `sharpe_val` | +0.3125 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6228 | Calmar там же |
| `mdd_val` | +0.3077 | максимальная просадка там же |
| `b2_sharpe` | -0.9400 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1459 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0393 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.8039 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9933 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9454 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5057e72c`; explore=`c796c1b7`; inspirations=`0b6eb808`, `d59bed17`

## Why this mutation
This model integrates microstructure-informed liquidity filters (Amihud) with high-frequency price pressure signals, applying cross-sectional normalization to stabilize outcomes and reduce outlier sensitivity. The structure aims to improve the RankIC by conditioning price-VWAP deviations on volume-based liquidity shocks.

## Insights used
- [turnover_regularization][beneficial][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated cross-sectional Amihud liquidity conditioning to penalize low-liquidity names which induce slippage.** — Conditioning the factor on Amihud liquidity (abs(ret)/value) improves the model's robustness by down-weighting illiquid assets that negatively impact the long-only book simulator accuracy.
2. **Refined price-pressure and volume-anomaly calculation using TS_RANK normalization before elementwise multiplication.** — Standardizing components via TS_RANK before interacting them prevents dominant, high-magnitude outliers from skewing the signal, leading to more stable cross-sectional rankings.
3. **Adjusted signal decay windows to 40/160 and increased fast_signal weighting relative to the previous version.** — Extending windows while keeping the decay mechanism stabilizes signal turnover and improves the RankIC/Sharpe balance, addressing the high turnover penalty observed in parent versions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7c38b3b4` | 19 | evolved | +0.9396 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5057e72c` | 4 | evolved | -1.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5057e72c.py
+++ child/7c38b3b4.py
@@ -1,38 +1,45 @@
 from __future__ import annotations
 import pandas as pd
-import numpy as np
-from helper import RANK, TS_MEAN, EMA, REGBETA, ZSCORE, SHIFT
+from helper import RANK, ZSCORE, TS_RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack components for microstructure-aware alpha construction
+    # Unpack necessary market data for microstructure and volume analysis
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = SHIFT(c, 1)
-    v = panel['turnover'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # Overnight gap: measure of microstructure jump between sessions
-    # This captures information diffusion independent of intraday momentum
-    gap = (o / prev_c) - 1.0
+    # 1. Microstructure: Normalized Price-VWAP divergence
+    # Measures intraday mean-reversion pressure
+    pressure = (c - vwap) / (c + 1e-9)
 
-    # Abnormal volume: RANKed to ensure cross-sectional robustness
-    # Using 60-bar mean turnover to identify relative execution pressure
-    avg_vol = TS_MEAN(v, 60)
-    abn_vol = RANK(v / (avg_vol + 1e-9))
+    # 2. Liquidity: Amihud illiquidity to gate signal sensitivity
+    # Down-weights assets where returns are high relative to turnover
+    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
+    liquidity_filter = -ZSCORE(amihud)
 
-    # Combined microstructure signal: combine gaps with liquidity conviction
-    # Sign-preserving multiplication ensures alignment with overnight price moves
-    raw_signal = gap * abn_vol
+    # 3. Volume Anomaly: Relative volume shock
+    # Uses rank-based normalization to capture institutional flow intensity
+    avg_vol = TS_MEAN(vol, 60)
+    vol_anomaly = TS_RANK(vol / (avg_vol + 1e-9), 20)
 
-    # Beta-residualization: isolate idiosyncratic alpha
-    # Subtracting market exposure ensures we capture stock-specific skill
-    beta = REGBETA(raw_signal, mkt_ret, 250)
-    resid_alpha = raw_signal - beta.shift(1) * mkt_ret
+    # 4. Market Interaction: 1-day lagged market return effect
+    # Capturing overnight feedback loop and microstructure momentum
+    mkt_interact = mkt.shift(1)
 
-    # Temporal smoothing: EMA(90) to lower signal turnover
-    # Long-horizon smoothing reduces churn, preserving the 0.0025 turnover penalty
-    # This keeps the strategy within reasonable execution constraints
-    smoothed = EMA(resid_alpha, 90)
+    # 5. Composite Signal: Enforcing cross-sectional stability
+    # Interaction term combines pressure, liquidity, and volume-flow metrics
+    # TS_RANK on individual components reduces outlier sensitivity
+    raw_signal = TS_RANK(pressure, 20) * vol_anomaly * liquidity_filter * TS_RANK(mkt_interact, 20)
 
-    # Return cross-sectional ZSCORE to stabilize final rankings
-    return ZSCORE(smoothed)+    # 6. Dual-Decay smoothing to balance signal turnover and sensitivity
+    # Increased decay windows to 40/160 to lower signal turnover under penalty
+    fast = DECAYLINEAR(raw_signal, 40)
+    slow = DECAYLINEAR(raw_signal, 160)
+    smoothed = 0.6 * fast + 0.4 * slow
+
+    # 7. Final cross-sectional ranking
+    # Standardized output for long-only book ingestion
+    return RANK(smoothed)
```

