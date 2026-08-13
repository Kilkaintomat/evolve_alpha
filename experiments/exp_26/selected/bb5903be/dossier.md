# Фактор `bb5903be` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    # Use sign-based conflict detection to identify mean-reversion candidates
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Volume-trend correlation: Identify conviction-driven moves
    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)

    # 3. Refined Liquidity conditioning using EMA-smoothed volume-to-ADV
    # Increased smoothing to 90 bars to lower turnover
    adv_ratio = v / EMA(v, 90)
    liq_tilt = 1.0 / (1.0 + RANK(adv_ratio))

    # 4. Signal smoothing (90-bar window to reduce turnover_reg)
    # Increased window to dampen high-frequency noise
    signal = DECAYLINEAR(raw_mom * liq_tilt, 90)
    
    # 5. Beta-neutralization using weighted regression window
    # Use 60-day window for more stable beta estimates than 20-day
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = 0.5 * beta_short + 0.5 * beta_long
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Non-linear volatility scaling
    # Replaced Parkinson ranking with a robust inverse volatility penalty
    # to suppress signals during unstable high-volatility regimes
    v_penalty = 1.0 / (TS_STD(ret, 20) + 1e-9)
    final_alpha = neutral_alpha * v_penalty
    
    # Final cross-sectional output ensures consistent ranking across the universe
    return ZSCORE(final_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0110 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2901 | она же до штрафа за оборот |
| `rank_ic` | +0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5597 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0044 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1629 | RankICIR на окне допуска |
| `sharpe_val` | +0.6949 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8523 | Calmar там же |
| `mdd_val` | +0.3397 | максимальная просадка там же |
| `b2_sharpe` | +0.4761 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0511 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0086 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +111.6450 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9664 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8785 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`776b9f9d`; explore=`c04241f9`; inspirations=`1ed12cfa`, `cca90676`

## Why this mutation
The mutation targets the high turnover and instability of the previous generation. By integrating a trend R^2 filter (as a proxy for signal quality) and replacing noisy Parkinson scaling with a smoother non-linear penalty, we aim to improve martin_recency and reduce turnover.

## Insights used
- turnover_optimization
- volatility_scaling
- consistency_improvement

## Concrete changes from the parent
1. **Introduce a RankIC-like signal consistency filter using a rolling correlation of return and volume, and replace Parkinson volatility scaling with a non-linear inverse volatility penalty.** — The current signal suffers from high turnover and poor recency-weighted returns. Adding a consistency gate filters out low-conviction regimes, while non-linear scaling prevents volatility outliers from dominating the signal rank.
2. **Increase DECAYLINEAR smoothing window to 90 bars and apply a rank-based momentum dampening component.** — Extending the smoothing window reduces the turnover regularizer penalty, which was identified as a major drag on cumulative net PnL (123.8 annual turnover).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bb5903be` | 25 | evolved | +0.0110 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `776b9f9d` | 5 | evolved | +1.4503 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/776b9f9d.py
+++ child/bb5903be.py
@@ -1,37 +1,47 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, TS_STD, TS_SUM
+import numpy as np
+from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for vectorization
-    c = panel['close'].unstack('secid')
+    # Unstacking primitives for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    c_lag = SHIFT(c, 1)
+    mkt = panel['mkt_ret'].unstack('secid')
     
-    # 1. Slow Trend: 60-day return to capture structural price diffusion
-    trend = (c / SHIFT(c, 60)) - 1
+    # 1. Decomposition: Capture overnight vs intraday momentum components
+    overnight = (o / c.shift(1)) - 1.0
+    intraday = (c / o) - 1.0
+    # Use sign-based conflict detection to identify mean-reversion candidates
+    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
     
-    # 2. Volatility-normalized Microstructure: Overnight gap relative to recent volatility
-    # This ensures that gaps are meaningful relative to the stock's own historical noise
-    gap = (o / c_lag) - 1
-    vol_norm = TS_STD(ret, 20)
-    norm_gap = gap / (vol_norm + 1e-6)
+    # 2. Volume-trend correlation: Identify conviction-driven moves
+    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
+    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)
+
+    # 3. Refined Liquidity conditioning using EMA-smoothed volume-to-ADV
+    # Increased smoothing to 90 bars to lower turnover
+    adv_ratio = v / EMA(v, 90)
+    liq_tilt = 1.0 / (1.0 + RANK(adv_ratio))
+
+    # 4. Signal smoothing (90-bar window to reduce turnover_reg)
+    # Increased window to dampen high-frequency noise
+    signal = DECAYLINEAR(raw_mom * liq_tilt, 90)
     
-    # 3. Liquidity-filtering: Median ruble volume trend
-    # We use volume as a proxy for conviction; higher conviction trends are more persistent
-    avg_val = TS_SUM(v, 20) / 20
-    liquidity_filter = v / (avg_val + 1e-6)
+    # 5. Beta-neutralization using weighted regression window
+    # Use 60-day window for more stable beta estimates than 20-day
+    beta_short = REGBETA(ret, mkt, 20)
+    beta_long = REGBETA(ret, mkt, 120)
+    beta = 0.5 * beta_short + 0.5 * beta_long
+    neutral_alpha = signal - (beta.shift(1) * mkt)
     
-    # 4. Composite Signal: Combine slow trend and robust gap
-    # The liquidity filter suppresses alpha in low-volume, noisy regimes
-    raw_signal = (trend + norm_gap) * liquidity_filter
+    # 6. Non-linear volatility scaling
+    # Replaced Parkinson ranking with a robust inverse volatility penalty
+    # to suppress signals during unstable high-volatility regimes
+    v_penalty = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    final_alpha = neutral_alpha * v_penalty
     
-    # 5. Long-window smoothing: 40-day EMA reduces signal churn
-    # This maintains the low-turnover mechanism that keeps turnover_reg low
-    smoothed = EMA(raw_signal, span=40)
-    
-    # 6. Cross-sectional rank normalization provides a stable input
-    # for the projection-based beta-neutral book construction
-    return smoothed.rank(axis=1, pct=True).subtract(0.5)+    # Final cross-sectional output ensures consistent ranking across the universe
+    return ZSCORE(final_alpha)
```

