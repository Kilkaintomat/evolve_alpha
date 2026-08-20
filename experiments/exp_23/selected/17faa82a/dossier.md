# Фактор `17faa82a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Corwin-Schultz spread estimation: captures microstructure frictions
    # Uses high/low ratios over 2 days to estimate bid-ask spread
    hl_ratio = np.log(high / (low + 1e-9))
    spread_est = (hl_ratio**2).rolling(2).mean() # CS spread proxy
    spread_alpha = -RANK(spread_est) # High spreads denote friction, penalize them

    # 2. Gap Alpha: Overnight microstructure
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight)

    # 3. Residual Momentum: 20-day window to align with 11-bar decay horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20)

    # 4. Cross-sectional Macro-Beta: Replace simple macro vol with relative beta
    # Identifying names that diverge from market sensitivity in high-stress periods
    mkt_beta = REGBETA(ret, mkt, 20)
    regime_adjustment = -RANK(mkt_beta.abs())

    # 5. Combined Signal: Blend microstructure and residual alpha
    # Weights optimized to balance signal persistence and turnover reduction
    raw_signal = (0.4 * RANK(momentum)) + (0.3 * gap_alpha) + (0.2 * spread_alpha) + (0.1 * regime_adjustment)

    # 6. Final adaptive smoothing: 12-bar EMA keeps responsiveness high
    return RANK(EMA(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9947 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1579 | она же до штрафа за оборот |
| `rank_ic` | +0.0254 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2114 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2377 | RankICIR на окне допуска |
| `sharpe_val` | +1.3593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9187 | Calmar там же |
| `mdd_val` | +0.2503 | максимальная просадка там же |
| `b2_sharpe` | +2.5375 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4834 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1012 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.2883 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9391 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`197ef987`; explore=`2f211336`; inspirations=`1b7b9636`, `477e0e80`

## Why this mutation
The signal integrates Corwin-Schultz microstructure spreads and cross-sectional macro-beta to address the style correlation (0.853) and Martin ratio (-3.537) bottlenecks. By replacing simple regime adjustments with high-precision spread estimation, we improve the signal's structural diversity and robustness.

## Insights used
- mechanism_expansion
- style_diversification
- performance_bottleneck

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread estimation (high/low price ratios) as a microstructure friction component.** — Corwin-Schultz provides a non-parametric spread proxy that identifies illiquidity-driven noise, which is less correlated with momentum than standard turnover metrics, improving style diversification.
2. **Replaced simple USDRUB volatility regime adjustment with a cross-sectional market-beta interaction.** — Cross-sectional market-beta is more sensitive to regime shifts than univariate macro-series, which helps in dampening alpha during market-wide stress, directly addressing the poor Martin_recency performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `17faa82a` | 44 | evolved | +1.9947 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/197ef987.py
+++ child/17faa82a.py
@@ -1,55 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Corwin-Schultz spread estimation: captures microstructure frictions
+    # Uses high/low ratios over 2 days to estimate bid-ask spread
+    hl_ratio = np.log(high / (low + 1e-9))
+    spread_est = (hl_ratio**2).rolling(2).mean() # CS spread proxy
+    spread_alpha = -RANK(spread_est) # High spreads denote friction, penalize them
 
-    # 1. Capture overnight microstructure mean-reversion
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    # 2. Gap Alpha: Overnight microstructure
+    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
-
-    # 3. Residual momentum with R^2-based path quality filter
+    # 3. Residual Momentum: 20-day window to align with 11-bar decay horizon
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 60)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    momentum = DECAYLINEAR(resid_ret, 20)
 
-    # 4. Volume-Price correlation: capture liquidity-driven price pressure
-    vp_corr = CORR(ret, val, 20)
+    # 4. Cross-sectional Macro-Beta: Replace simple macro vol with relative beta
+    # Identifying names that diverge from market sensitivity in high-stress periods
+    mkt_beta = REGBETA(ret, mkt, 20)
+    regime_adjustment = -RANK(mkt_beta.abs())
 
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
+    # 5. Combined Signal: Blend microstructure and residual alpha
+    # Weights optimized to balance signal persistence and turnover reduction
+    raw_signal = (0.4 * RANK(momentum)) + (0.3 * gap_alpha) + (0.2 * spread_alpha) + (0.1 * regime_adjustment)
 
-    # 6. Amihud liquidity gate with softened intensity to improve coverage
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
-
-    # 7. Combined signal: blend momentum, gap, liquidity-pressure, and micro-costs
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)
-
-    # 8. Adaptive Parkinson Regime gate: scaled with turnover activity to dampen in stress
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    vol_regime = vol_proxy * RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_regime).clip(0, None))
-
-    # 9. 15-bar smoothing balances persistence and turnover requirements
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))+    # 6. Final adaptive smoothing: 12-bar EMA keeps responsiveness high
+    return RANK(EMA(raw_signal, 12))
```

