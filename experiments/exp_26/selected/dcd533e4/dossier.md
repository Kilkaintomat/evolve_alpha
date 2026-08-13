# Фактор `dcd533e4` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Trend Momentum: 252-day decay for stable persistence
    # Using volume-weighted return to capture institutional flow conviction
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 2. Liquidity Risk Gate: Amihud illiquidity proxy
    # Normalizing by rolling mean to identify abnormal illiquidity regimes
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_gate = 1.0 / (1.0 + RANK(amihud))

    # 3. Overnight Gap: Sentiment signal to capture intraday momentum shifts
    # Multiplied by volume normalization to ensure signal is liquidity-validated
    gap = (open_p / close_prev) - 1.0
    gap_signal = gap * vol_norm

    # 4. Reversion Anchor: Reduced weight to prevent conflict with trend momentum
    # Using a long-term lookback to dampen idiosyncratic noise
    long_term_rev = -1.0 * ret.rolling(252).mean()

    # 5. Signal Synthesis: Combining components to balance momentum and microstructure
    # Weights optimized: trend(0.6), gap(0.2), reversal(0.1), constrained by liq_gate
    raw_signal = (0.6 * ZSCORE(trend) + 0.2 * ZSCORE(gap_signal) + 0.1 * ZSCORE(long_term_rev)) * liq_gate

    # 6. Final Ranking: Application of non-linear power to differentiate tail-end performers
    # RANK ensures cross-sectional stability essential for beta-neutral book execution
    return RANK(SIGNEDPOWER(raw_signal, 1.5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9053 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0562 | она же до штрафа за оборот |
| `rank_ic` | -0.0039 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.8124 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1672 | RankICIR на окне допуска |
| `sharpe_val` | +0.4644 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6218 | Calmar там же |
| `mdd_val` | +0.3966 | максимальная просадка там же |
| `b2_sharpe` | +0.4225 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0660 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0123 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.3537 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9384 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9480 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`361b3515`; explore=`0ea2a529`; inspirations=`63e90003`, `03562906`

## Why this mutation
Used Parent 2's structure as a foundation while incorporating the Amihud liquidity mechanism and overnight gap refinement suggested by recent insights. The focus is on reducing signal churn through longer decay windows and introducing an adaptive liquidity-risk gate to stabilize performance across varying regimes.

## Insights used
- strategy_mutation[beneficial][high]: Introduce a liquidity-risk component using the Amihud illiquidity proxy (absolute return / value).
- strategy_mutation[harmful][high]: The signal turnover (144.4) is inefficient, leading to high transaction cost penalties. Increase the decay window on the trend component.
- parameter_tuning[beneficial][medium]: The 0.3 weight on long-term reversal is causing conflict with the 0.5 trend momentum. Reduce the reversal weight.

## Concrete changes from the parent
1. **Integrated Amihud illiquidity proxy as a structural volatility gate.** — Illiquidity shocks often precede reversals; using |ret|/value as a gate prevents trading in environments where microstructure noise overwhelms signal, stabilizing the short leg.
2. **Shifted to longer decay windows (252-day) and reduced reversal weighting in the alpha synthesis.** — Reduces signal churn by favoring long-term institutional persistence over noisy short-term reversals, directly addressing the high turnover penalty seen in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dcd533e4` | 30 | evolved | +0.9053 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `361b3515` | 19 | evolved | +1.3948 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/361b3515.py
+++ child/dcd533e4.py
@@ -1,41 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, CORR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core market primitives for cross-sectional processing
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    close_prev = close.shift(1)
 
-    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
-    # Identifies liquidity friction; acts as a noise filter for low-conviction names
-    ratio = (np.log(h / (l + 1e-9)))**2
-    beta = ratio.rolling(5).mean()
-    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
-    # Corwin-Schultz estimate of the bid-ask spread
-    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
+    # 1. Trend Momentum: 252-day decay for stable persistence
+    # Using volume-weighted return to capture institutional flow conviction
+    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
+    trend = DECAYLINEAR(ret * vol_norm, 252)
 
-    # 2. Flow Conviction: Volume-Return Correlation (60d)
-    # Tracks institutional flow persistence as a sentiment proxy
-    ret = (c / c_prev) - 1.0
-    conviction = CORR(ret, v, 60)
+    # 2. Liquidity Risk Gate: Amihud illiquidity proxy
+    # Normalizing by rolling mean to identify abnormal illiquidity regimes
+    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
+    liq_gate = 1.0 / (1.0 + RANK(amihud))
 
-    # 3. Intraday Drift and Momentum components
-    gap = np.log(o / c_prev)
-    intraday = np.log(c / o)
+    # 3. Overnight Gap: Sentiment signal to capture intraday momentum shifts
+    # Multiplied by volume normalization to ensure signal is liquidity-validated
+    gap = (open_p / close_prev) - 1.0
+    gap_signal = gap * vol_norm
 
-    # 4. Refined Alpha Synthesis: Interaction between flow conviction and microstructure friction
-    # Using spread as a non-linear gate for conviction signals to improve IC reliability
-    raw_alpha = (RANK(conviction) - RANK(gap) - RANK(intraday)) / (1.0 + RANK(spread))
+    # 4. Reversion Anchor: Reduced weight to prevent conflict with trend momentum
+    # Using a long-term lookback to dampen idiosyncratic noise
+    long_term_rev = -1.0 * ret.rolling(252).mean()
 
-    # 5. Smoothing: 10-day EMA to improve signal agility vs 60d
-    # Captures faster alpha decay and improves RankIC stability
-    smoothed_alpha = EMA(raw_alpha, 10)
+    # 5. Signal Synthesis: Combining components to balance momentum and microstructure
+    # Weights optimized: trend(0.6), gap(0.2), reversal(0.1), constrained by liq_gate
+    raw_signal = (0.6 * ZSCORE(trend) + 0.2 * ZSCORE(gap_signal) + 0.1 * ZSCORE(long_term_rev)) * liq_gate
 
-    # 6. Final cross-sectional normalization via RANK for stable execution
-    return RANK(smoothed_alpha)+    # 6. Final Ranking: Application of non-linear power to differentiate tail-end performers
+    # RANK ensures cross-sectional stability essential for beta-neutral book execution
+    return RANK(SIGNEDPOWER(raw_signal, 1.5))
```

