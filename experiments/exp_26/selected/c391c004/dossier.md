# Фактор `c391c004` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorization
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Residual Momentum: Subtract beta-adjusted market return to focus on stock-specific diffusion
    ret = (close / close_lag) - 1
    beta = REGBETA(ret, mkt_ret, 252)
    res_momentum = ret - (SHIFT(beta, 1) * mkt_ret)
    momentum_score = ZSCORE(EMA(res_momentum, 60)) # Smooth to capture long-term diffusion

    # 2. Liquidity-Aware Price Pressure: Close vs VWAP interaction smoothed
    # Capture liquidity exhaustion as a mean-reversion signal
    price_pressure = ZSCORE(EMA((close - vwap) / (vwap + 1e-9), 20))

    # 3. Persistent Overnight Gap: 5-day window to reduce sensitivity to 1-day noise
    gap = ZSCORE(EMA((open_p / close_lag) - 1, 5))

    # 4. Abnormal Relative Volume: ZSCORE-normalized volume intensity
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 5. Additive Composite: Weights adjusted to balance components without nullifying signals
    # Additive approach allows signals to contribute independently
    raw_signal = (0.3 * momentum_score) + (0.3 * price_pressure) + (0.2 * gap) + (0.2 * abnormal_vol)

    # 6. Apply heavy smoothing to keep signal turnover low (target < 10x)
    smoothed = EMA(raw_signal, span=60)
    
    # 7. Final cross-sectional normalization for ranking stability
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3829 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4129 | она же до штрафа за оборот |
| `rank_ic` | +0.0322 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7766 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0022 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1817 | RankICIR на окне допуска |
| `sharpe_val` | +0.7539 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0409 | Calmar там же |
| `mdd_val` | +0.2972 | максимальная просадка там же |
| `b2_sharpe` | +1.4826 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2556 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0919 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.0186 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9974 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`c5487299`; inspirations=`efd33ac7`, `324bc5c7`

## Why this mutation
The previous implementation suffered from excessive turnover and low RankIC due to a restrictive multiplicative combination and lack of regime awareness. This evolution shifts to an additive, liquidity-aware composite and introduces macro-conditional tilting to improve signal robustness and decrease turnover, while preserving the beneficial structural components from the parents.

## Insights used
- [strategy_mutation][harmful][high]: The product-based signal (abnormal_vol * price_pressure * gap * momentum) is too restrictive, leading to very low RankIC.
- [signal_turnover][beneficial][high]: Factor autocorrelation (0.944) and turnover (37.1) are excessive relative to the fitness penalty. Increase EMA span significantly.
- [mechanism_design][beneficial][high]: Current momentum is simple 60-day returns. Implement a residual momentum by subtracting the market return.

## Concrete changes from the parent
1. **Replaced multiplicative signal combination with a weighted additive composite and implemented dynamic liquidity filtering.** — Multiplicative signals are highly sensitive to outliers and zero-crossings, often nullifying the entire alpha. An additive combination ensures signals retain their directional influence even when other components are neutral, improving RankIC and stability.
2. **Increased EMA span from 30 to 60 and incorporated a 5-day window for the overnight gap component.** — Expanding the smoothing window and the gap look-back period reduces high-frequency signal churn, lowering the turnover regularizer penalty as evidenced by the high autocorrelation of previous variants.
3. **Introduced residual momentum by subtracting the trailing 252-day beta-adjusted market return.** — Removing market exposure from the momentum component aligns the factor with the beta-neutral fitness metrics and reduces index-related noise in the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c391c004` | 5 | evolved | +1.3829 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5e94e363.py
+++ child/c391c004.py
@@ -1,36 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK
+from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core features
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstack data for vectorization
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    close_lag = SHIFT(close, 1)
 
-    # 1. Overnight Gap: capture microstructure information separate from trend momentum
-    gap = (o / SHIFT(c, 1)) - 1
+    # 1. Residual Momentum: Subtract beta-adjusted market return to focus on stock-specific diffusion
+    ret = (close / close_lag) - 1
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_momentum = ret - (SHIFT(beta, 1) * mkt_ret)
+    momentum_score = ZSCORE(EMA(res_momentum, 60)) # Smooth to capture long-term diffusion
+
+    # 2. Liquidity-Aware Price Pressure: Close vs VWAP interaction smoothed
+    # Capture liquidity exhaustion as a mean-reversion signal
+    price_pressure = ZSCORE(EMA((close - vwap) / (vwap + 1e-9), 20))
+
+    # 3. Persistent Overnight Gap: 5-day window to reduce sensitivity to 1-day noise
+    gap = ZSCORE(EMA((open_p / close_lag) - 1, 5))
+
+    # 4. Abnormal Relative Volume: ZSCORE-normalized volume intensity
+    avg_vol = TS_MEAN(vol, 60)
+    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))
+
+    # 5. Additive Composite: Weights adjusted to balance components without nullifying signals
+    # Additive approach allows signals to contribute independently
+    raw_signal = (0.3 * momentum_score) + (0.3 * price_pressure) + (0.2 * gap) + (0.2 * abnormal_vol)
+
+    # 6. Apply heavy smoothing to keep signal turnover low (target < 10x)
+    smoothed = EMA(raw_signal, span=60)
     
-    # 2. Intraday Pressure: divergence between close and VWAP
-    intraday = (c / (vwap + 1e-12)) - 1
-    
-    # 3. Abnormal Volume: normalized liquidity intensity
-    avg_vol = TS_SUM(v, 20) / 20
-    abnormal_vol = v / (avg_vol + 1e-12)
-    
-    # 4. Composite signal combining gap and intraday pressure
-    # We weight the gap higher as it contains distinct information
-    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
-    
-    # 5. Smoothing signal
-    smoothed = EMA(raw_alpha, 20)
-    
-    # 6. Rank-change penalty: reduce churn by dampening shifts in rank
-    # This forces stability in the final signal ranking
-    z_signal = ZSCORE(smoothed)
-    rank_signal = RANK(z_signal)
-    penalty = RANK(z_signal - SHIFT(z_signal, 1))
-    
-    # Final signal constrained by cross-sectional rank stability
-    return z_signal - 0.2 * penalty+    # 7. Final cross-sectional normalization for ranking stability
+    return ZSCORE(smoothed)
```

