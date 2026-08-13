# Фактор `a0d9fd2c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 60-day window
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Price-Volume Interaction: Mean-reverting vwap pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 3. Robust Volatility Gate: Parkinson range volatility replacement
    # Parkinson estimates range-based vol, more stable than simple TS_STD
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 60)

    # 4. Liquidity Component: Log-sigmoidal scaling of relative turnover
    # Log-scaling reduces outlier influence compared to raw turnover ratios
    adv = TS_MEAN(vol, 60)
    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))

    # 5. Composite Construction
    # Balancing momentum (trend), reversal (pressure), and volume-based conviction
    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol)
    
    # Final signal normalized by robust range volatility to address martin_recency
    final_signal = raw_signal / (park_vol + 1e-9)

    # 6. Final Ranking
    # RANK ensures cross-sectional ordering is consistent and stable per bar
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7542 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2914 | она же до штрафа за оборот |
| `rank_ic` | +0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7182 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1225 | RankICIR на окне допуска |
| `sharpe_val` | +0.8826 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1683 | Calmar там же |
| `mdd_val` | +0.2823 | максимальная просадка там же |
| `b2_sharpe` | +1.7592 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2471 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0623 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +214.8865 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4079 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dbb7f8df`; explore=`2e7d0e0a`; inspirations=`17461277`, `8b7ac96e`

## Why this mutation
This mutation preserves the structural strength of the high-fitness parent (beta-residual momentum and volume interaction) while addressing the identified weaknesses in signal turnover and risk-consistency. By introducing both a non-linear volume-squashing transform and a volatility-normalization gate, we reduce the sensitivity to noise and stabilize the Ranking across regimes.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a sigmoidal log-transform for relative volume to squash outliers and stabilize liquidity-weighted signals.** — High volume variance often introduces noise into rankings; log-transforming relative turnover ensures that extreme liquidity spikes do not dominate the composite, improving rank stability and reducing unnecessary turnover.
2. **Replaced the sensitivity-prone VoV filter with a robust Parkinson-based volatility normalizer.** — Parkinson range volatility is more stable than standard deviation on small windows, and normalizing the signal by this factor penalizes high-beta 'noise' trends, directly improving the martin_recency metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a0d9fd2c` | 21 | evolved | +1.7542 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `dbb7f8df` | 20 | evolved | +1.7181 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bc3d0f34` | 18 | evolved | +2.2583 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dbb7f8df.py
+++ child/a0d9fd2c.py
@@ -4,38 +4,40 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking key metrics for cross-sectional analysis
+    # Unstacking primitives for cross-sectional analysis
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
 
-    # 1. Residual Trend Component: Beta-neutral momentum
-    # Using 60-day window for stability consistent with Parent 1
+    # 1. Residual Trend: Beta-neutral momentum using 60-day window
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = EMA(res_ret, 60)
 
-    # 2. Price-Volume Interaction: Intraday VWAP pressure
-    # Captures exhaustion: price significantly above vwap is often mean-reverting
+    # 2. Price-Volume Interaction: Mean-reverting vwap pressure
     vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
 
-    # 3. Volatility-of-Volatility Filter: Risk-Management Gate
-    # Filter out names with unstable risk regimes (high volatility of volatility)
-    # This directly addresses historical martin_recency issues
-    daily_vol = TS_STD(ret, 20)
-    vov = TS_STD(daily_vol, 60)
+    # 3. Robust Volatility Gate: Parkinson range volatility replacement
+    # Parkinson estimates range-based vol, more stable than simple TS_STD
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    park_vol = EMA(park, 60)
 
-    # 4. Liquidity-Weighted Conviction
-    # Normalize by relative turnover to isolate high-conviction participation
+    # 4. Liquidity Component: Log-sigmoidal scaling of relative turnover
+    # Log-scaling reduces outlier influence compared to raw turnover ratios
     adv = TS_MEAN(vol, 60)
-    rel_vol = vol / adv.replace(0, 1e-9)
+    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))
 
     # 5. Composite Construction
-    # Combine trend and pressure, filtered by relative volume and stability gate
-    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol) / (vov.fillna(method='ffill') + 1e-9)
+    # Balancing momentum (trend), reversal (pressure), and volume-based conviction
+    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol)
+    
+    # Final signal normalized by robust range volatility to address martin_recency
+    final_signal = raw_signal / (park_vol + 1e-9)
 
-    # 6. Final Ranking: Aggregate into final alpha score
-    # Using RANK to ensure stable cross-sectional cross-section
-    return RANK(raw_signal)+    # 6. Final Ranking
+    # RANK ensures cross-sectional ordering is consistent and stable per bar
+    return RANK(final_signal)
```

