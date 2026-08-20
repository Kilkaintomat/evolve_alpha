# Фактор `a1ef608a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    # Using adjusted close for returns and volume for flow analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
    # Identifies liquidity friction; acts as a noise filter for low-conviction names
    ratio = (np.log(h / (l + 1e-9)))**2
    beta = ratio.rolling(5).mean()
    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Flow Conviction: Volume-Return Correlation (60d)
    # Tracks institutional flow persistence; prevents noise-driven reversal signals
    ret = (c / c_prev) - 1.0
    conviction = CORR(ret, v, 60)

    # 3. Microstructure Components: Gap and Intraday Drift
    # Decomposing the price return into distinct informational segments
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 4. Additive Alpha Synthesis: Combining flow, microstructure, and liquidity
    # Additive structure prevents component nullification found in multiplicative designs
    # Sign choices based on microstructure mean-reversion anomalies
    raw_alpha = RANK(conviction) - RANK(gap) - RANK(intraday)

    # 5. Liquidity-based signal gating
    # Damping signals in high-spread (low-liquidity) environments to preserve IC
    gated_alpha = raw_alpha / (1.0 + RANK(spread))

    # 6. Smoothing: 60-day EMA to control turnover
    # Reduces excess churning and aligns with targeted low-turnover regime
    smoothed_alpha = EMA(gated_alpha, 60)

    # 7. Final cross-sectional normalization for stable execution
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3282 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3527 | она же до штрафа за оборот |
| `rank_ic` | -0.0014 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8179 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1312 | RankICIR на окне допуска |
| `sharpe_val` | +0.2804 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4652 | Calmar там же |
| `mdd_val` | +0.4048 | максимальная просадка там же |
| `b2_sharpe` | -0.3560 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0601 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0380 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.7952 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3311ee17`; explore=`64169dbc`; inspirations=`2a91a6ad`, `77157663`

## Why this mutation
I am replacing the noisy, high-turnover multiplicative composite alpha with an additive structure incorporating robust liquidity-based filtering and longer-horizon trend conviction to fix the near-zero RankIC. This design uses Corwin-Schultz spread to filter noise and a 60-day EMA to reduce turnover, directly addressing the signal stability and turnover failures observed in recent lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Transitioned from multiplicative composite alpha to an additive structure with normalized components.** — Multiplicative interactions can lead to signal nullification if any component is near zero; additive components provide a more robust and predictable signal directionality, helping improve RankIC.
2. **Increased signal smoothing horizon from 10 days to 60 days.** — High turnover (101.2) significantly penalized performance; longer-term smoothing is necessary to stabilize the ranking and meet the 10x turnover target.
3. **Integrated Corwin-Schultz spread estimation to filter for liquidity-based microstructure noise.** — Liquidity-based filtering helps isolate alpha in more robust assets, reducing the impact of noise-dominated, low-liquidity price action.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a1ef608a` | 18 | evolved | +1.3282 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3311ee17` | 17 | evolved | +0.9128 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a6e03cea` | 16 | evolved | +0.5122 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3311ee17.py
+++ child/a1ef608a.py
@@ -1,49 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_CORR
+from helper import RANK, EMA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core market primitives for signal synthesis
+    # Unstack core market primitives for cross-sectional processing
+    # Using adjusted close for returns and volume for flow analysis
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    prev_c = c.shift(1)
     v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Multi-scale Corwin-Schultz spread proxy to stabilize liquidity friction
-    # Combining 5d and 20d windows reduces noise compared to a single-scale estimate
-    def get_spread(win):
-        ratio = (np.log(h / (l + 1e-9)))**2
-        beta = ratio.rolling(win).mean()
-        gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
-        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
+    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
+    # Identifies liquidity friction; acts as a noise filter for low-conviction names
+    ratio = (np.log(h / (l + 1e-9)))**2
+    beta = ratio.rolling(5).mean()
+    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
+    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
 
-    # Blend spreads to capture both short-term market impact and long-term liquidity risk
-    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)
+    # 2. Flow Conviction: Volume-Return Correlation (60d)
+    # Tracks institutional flow persistence; prevents noise-driven reversal signals
+    ret = (c / c_prev) - 1.0
+    conviction = CORR(ret, v, 60)
 
-    # 2. Volume-weighted Amihud illiquidity: identifies names with higher price sensitivity
-    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
+    # 3. Microstructure Components: Gap and Intraday Drift
+    # Decomposing the price return into distinct informational segments
+    gap = np.log(o / c_prev)
+    intraday = np.log(c / o)
 
-    # 3. Overnight liquidity gap: captures information diffusion gaps
-    gap = (o - prev_c) / (c + 1e-9)
-    
-    # 4. Macro Filter: USDRUB change to filter regime-inconsistent returns
-    fx_change = (usdrub / usdrub.shift(1)) - 1
-    macro_bias = np.tanh(fx_change * 50) # Use tanh for smooth, bounded regime conditioning
+    # 4. Additive Alpha Synthesis: Combining flow, microstructure, and liquidity
+    # Additive structure prevents component nullification found in multiplicative designs
+    # Sign choices based on microstructure mean-reversion anomalies
+    raw_alpha = RANK(conviction) - RANK(gap) - RANK(intraday)
 
-    # 5. Alpha synthesis: Spread friction and Amihud scaled by gap and macro bias
-    # Incorporating amihud helps differentiate structural liquidity from noise
-    raw_signal = - (gap * (spread + amihud) * macro_bias)
+    # 5. Liquidity-based signal gating
+    # Damping signals in high-spread (low-liquidity) environments to preserve IC
+    gated_alpha = raw_alpha / (1.0 + RANK(spread))
 
-    # 6. Smoothing: 40d EMA significantly reduces turnover compared to 10d
-    # This balances responsiveness with the high turnover penalty
-    smoothed = EMA(raw_signal, 40)
+    # 6. Smoothing: 60-day EMA to control turnover
+    # Reduces excess churning and aligns with targeted low-turnover regime
+    smoothed_alpha = EMA(gated_alpha, 60)
 
-    # 7. Cross-sectional RANK to enforce distribution stationarity
-    # Robust against outliers and ensures the B2 projection works on normalized ranks
-    return RANK(smoothed)+    # 7. Final cross-sectional normalization for stable execution
+    return RANK(smoothed_alpha)
```

