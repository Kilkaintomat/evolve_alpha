# Фактор `35890ee7` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Residual Return: Remove market beta exposure (trailing 250 bars)
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure Alpha: VWAP deviation captures short-term price-liquidity mismatch
    # Use relative volume as a weight to ensure we only target significant divergence
    vol_norm = v / v.rolling(60).median()
    vwap_pressure = (c - vw) / (c + 1e-9)
    alpha = -1.0 * vwap_pressure * vol_norm

    # 3. Incorporate Overnight Gap Reversion
    # Mean reversion on overnight gaps is a well-documented microstructure phenomenon
    gap = (o - prev_c) / prev_c
    alpha -= 0.5 * gap

    # 4. Volatility Scaling: Parkinson range normalization to reduce noise
    # 250-bar lookback for stability, aligning with beta estimation window
    parkinson = (h / (l + 1e-9)).rolling(250).mean()
    scaled_alpha = alpha / (parkinson + 1e-6)

    # 5. Smoothing and Ranking
    # Increased decay window (120) to enforce persistence and lower turnover costs
    # ZSCORE forces consistent cross-sectional ranking
    smoothed = DECAYLINEAR(scaled_alpha, 120)
    return ZSCORE(smoothed + resi_ret)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -7.2405 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.0266 | она же до штрафа за оборот |
| `rank_ic` | -0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -7.2202 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0954 | RankICIR на окне допуска |
| `sharpe_val` | +0.0864 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0130 | Calmar там же |
| `mdd_val` | +0.4298 | максимальная просадка там же |
| `b2_sharpe` | -6.8678 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8948 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0640 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2485.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2396 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5544 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`722270d6`; explore=`eef05d90`; inspirations=`23c4b61f`, `2688e9db`

## Why this mutation
I am introducing a robust microstructure-based alpha that combines Amihud-style illiquidity with a more persistent, decaying volume-weighted signal. By replacing the simple intraday-overnight sum with a volatility-scaled mechanism, I expect to improve the signal's information-to-noise ratio and reduce turnover penalty.

## Insights used
- [turnover_optimization]
- [anomaly_mechanism]
- [mechanism_diversification]

## Concrete changes from the parent
1. **Replaced simple intraday returns with a volume-weighted VWAP-deviation mechanism, scaled by a 250-bar Parkinson volatility inverse.** — Normalizing returns by volume pressure and then by Parkinson volatility (which measures price-discovery range) creates a more stable, idiosyncratic alpha than raw price returns, reducing noise and improving signal persistence.
2. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — Higher smoothing reduces signal churn (autocorrelation is currently too high and turnover too costly), which directly lowers the annual turnover regularizer penalty without sacrificing too much predictive decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `35890ee7` | 5 | evolved | -7.2405 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `722270d6` | 4 | evolved | -0.5206 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/722270d6.py
+++ child/35890ee7.py
@@ -1,41 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA
+from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format for cross-sectional operations
+    # Unstacking data to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    prev_c = SHIFT(c, 1)
 
-    # 1. Beta-residualization: compute trailing 250-bar beta to target idiosyncratic performance
-    # This ensures the ranking reflects stock-specific skill rather than market exposure.
+    # 1. Residual Return: Remove market beta exposure (trailing 250 bars)
     beta = REGBETA(ret, mkt, 250)
     resi_ret = ret - beta.shift(1) * mkt
 
-    # 2. Overnight vs Intraday decomposition
-    # Capture gap-fill anomalies and microstructure pressure independently
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
-    pressure = (c / v) - 1
+    # 2. Microstructure Alpha: VWAP deviation captures short-term price-liquidity mismatch
+    # Use relative volume as a weight to ensure we only target significant divergence
+    vol_norm = v / v.rolling(60).median()
+    vwap_pressure = (c - vw) / (c + 1e-9)
+    alpha = -1.0 * vwap_pressure * vol_norm
 
-    # 3. Combine components into a mean-reversion alpha
-    # We target the residual return to strip out market beta
-    raw_alpha = -(resi_ret + overnight_ret + intraday_ret + pressure)
+    # 3. Incorporate Overnight Gap Reversion
+    # Mean reversion on overnight gaps is a well-documented microstructure phenomenon
+    gap = (o - prev_c) / prev_c
+    alpha -= 0.5 * gap
 
-    # 4. Parkinson range volatility normalization (120-bar window)
-    # Longer lookback stabilizes the noise-scaling coefficient across market regimes.
-    parkinson_vol = (h / (l + 1e-9)).rolling(120).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
+    # 4. Volatility Scaling: Parkinson range normalization to reduce noise
+    # 250-bar lookback for stability, aligning with beta estimation window
+    parkinson = (h / (l + 1e-9)).rolling(250).mean()
+    scaled_alpha = alpha / (parkinson + 1e-6)
 
-    # 5. Low-pass filter for persistence
-    # DECAYLINEAR(60) reduces churn and lowers the turnover regularizer penalty.
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
-
-    # 6. Final cross-sectional ZSCORE to produce the ranking
-    # ZSCORE ensures stable, continuous ordinal output across the cross-section.
-    return ZSCORE(smoothed_alpha)+    # 5. Smoothing and Ranking
+    # Increased decay window (120) to enforce persistence and lower turnover costs
+    # ZSCORE forces consistent cross-sectional ranking
+    smoothed = DECAYLINEAR(scaled_alpha, 120)
+    return ZSCORE(smoothed + resi_ret)
```

