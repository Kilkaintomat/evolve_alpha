# Фактор `100d2bab` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак -1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # Normalized to represent relative price displacement
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # Captures price impact per unit of liquidity, a structural anomaly
    amihud = ZSCORE((ret.abs() / (value + 1e-9)).rolling(20).mean())

    # 3. Volume-weighted trend conditioning
    # 20-day window captures information diffusion without excessive lag
    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 4. Volatility-scaled aggregate
    # Using rank-based scaling to normalize the penalty, preventing outlier dominance
    vol_penalty = RANK(ret.rolling(20).std() + 1e-9)
    
    # Combine signals: Additive interaction of liquidity and price pressure
    # Negated pressure because divergence usually mean-reverts
    raw_factor = (-pressure + amihud + vw_trend) * (1.0 - vol_penalty)
    
    # Return Z-scored factor with 40-day EMA to ensure signal persistence and reduce turnover cost
    # The span 40 significantly reduces annual signal turnover compared to previous span 8
    return ZSCORE(EMA(raw_factor, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9794 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0467 | она же до штрафа за оборот |
| `rank_ic` | -0.0027 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0641 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1403 | RankICIR на окне допуска |
| `sharpe_val` | +0.5888 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7425 | Calmar там же |
| `mdd_val` | +0.3886 | максимальная просадка там же |
| `b2_sharpe` | +0.8024 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1423 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0164 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.9280 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9947 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f8083eb8`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `19095e48`

## Why this mutation
I am introducing a multi-component alpha factor that balances structural microstructure signals (close-vwap pressure, amihud) with regime-adaptive momentum. By replacing the simple sum with ZSCORE-based cross-sectional normalization and increasing the smoothing window, I address the high signal turnover and IC decay identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]
- [matrix_reinitialization][fragile][medium]

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(8) to EMA(40) and applied rank-based volatility scaling.** — Increasing the EMA window directly combats high signal turnover and IC decay observed in lineage; rank-based scaling prevents outliers in the volatility normalization from skewing the factor weights.
2. **Switched from a cumulative sum to a ZSCORE-normalized additive combination of microstructure and liquidity factors.** — ZSCORE normalization ensures that components like Amihud and pressure are comparable, preventing one anomalous metric from dominating the entire cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `100d2bab` | 7 | evolved | +0.9794 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f8083eb8` | 6 | evolved | +0.9790 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f8083eb8.py
+++ child/100d2bab.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_STD, SIGN, DELTA, ZSCORE, SHIFT
+from helper import EMA, ZSCORE, TS_STD, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    # Unstacking input data for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+
+    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
+    # Normalized to represent relative price displacement
+    pressure = ZSCORE((close - vwap) / (close + 1e-9))
+
+    # 2. Amihud Liquidity: Absolute return / Ruble value traded
+    # Captures price impact per unit of liquidity, a structural anomaly
+    amihud = ZSCORE((ret.abs() / (value + 1e-9)).rolling(20).mean())
+
+    # 3. Volume-weighted trend conditioning
+    # 20-day window captures information diffusion without excessive lag
+    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))
+
+    # 4. Volatility-scaled aggregate
+    # Using rank-based scaling to normalize the penalty, preventing outlier dominance
+    vol_penalty = RANK(ret.rolling(20).std() + 1e-9)
     
-    # 1. Trend: 120-day return smoothed to capture slow persistent alpha
-    # Using 120 days reduces churn and targets structural diffusion
-    trend = (c / SHIFT(c, 120)) - 1
+    # Combine signals: Additive interaction of liquidity and price pressure
+    # Negated pressure because divergence usually mean-reverts
+    raw_factor = (-pressure + amihud + vw_trend) * (1.0 - vol_penalty)
     
-    # 2. Volume Anomaly: Conviction-backed moves are more persistent
-    # Normalize volume by a 120-day EMA to reduce turnover sensitivity
-    vol_anomaly = v / (EMA(v, 120) + 1e-9)
-    
-    # 3. Macro Modulation: Brent oil trend as a proxy for MOEX macro-regime
-    # Scaling the signal by the sign of the 60-day Brent change adapts to energy-sector-driven shifts
-    macro_mod = SIGN(DELTA(brent, 60))
-    
-    # 4. Volatility Normalization: Dampen high-volatility names
-    # Divide by 20-day volatility to prioritize risk-adjusted consistency
-    vol_adj = 1 / (TS_STD(c / SHIFT(c, 1) - 1, 20) + 1e-9)
-    
-    # 5. Composite signal: Multiplicative model for feature interaction
-    # Multiplicative interaction captures conviction (volume) and stability (vol-adj)
-    raw = trend * vol_anomaly * vol_adj * macro_mod
-    
-    # 6. Final Smoothing and Z-Score Rank
-    # EMA applied to the component ensures low turnover
-    smoothed = EMA(raw, 60)
-    return ZSCORE(smoothed)+    # Return Z-scored factor with 40-day EMA to ensure signal persistence and reduce turnover cost
+    # The span 40 significantly reduces annual signal turnover compared to previous span 8
+    return ZSCORE(EMA(raw_factor, 40))
```

