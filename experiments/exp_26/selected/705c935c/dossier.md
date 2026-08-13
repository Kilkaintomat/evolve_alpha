# Фактор `705c935c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives: use adj_close for return calculations to stay consistent with corporate actions
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure Alpha: Fast intraday mean-reversion and overnight gap
    # Use 15-day EWMA to prioritize recent signals while keeping noise low
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    raw_mom = EMA(overnight + intraday, 15)

    # 2. Liquidity Alpha: Amihud-style proxy to dampen signal conviction in illiquid regimes
    # Helps avoid slippage-heavy assets that increase signals turnover penalty
    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    liq_filter = 1.0 / (1.0 + RANK(amihud))

    # 3. Volatility Scaling: Parkinson range to isolate security-specific tail risk
    # 20-day rolling window adjusts weight dynamically to individual asset volatility
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson)

    # 4. Composite Alpha Generation
    # Combine momentum with liquidity and volatility filters to stabilize rank
    alpha = raw_mom * liq_filter * vol_dampener

    # 5. Beta Neutralization: Isolate firm-specific return
    # Using 60d window for stable beta estimation as per standard practice
    beta = REGBETA(ret, mkt, 60)
    resid = alpha - (beta.shift(1) * mkt)

    # 6. Cross-sectional ranking for stable B2 construction
    # RANK ensures the input for the orthogonal projection is decorrelated from unit/beta space
    return RANK(resid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2422 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0931 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3504 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2248 | RankICIR на окне допуска |
| `sharpe_val` | +0.5156 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7894 | Calmar там же |
| `mdd_val` | +0.2996 | максимальная просадка там же |
| `b2_sharpe` | +0.2207 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0296 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0484 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.6360 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9939 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`38bba9a5`; explore=`0e003fd8`; inspirations=`d95b3c89`, `6e66773e`

## Why this mutation
I am introducing a multi-scale microstructure signal that blends rapid intraday mean-reversion with a liquidity-aware overnight gap mechanism. By moving from long-horizon (40d) smoothing to shorter-term, volatility-scaled components, I expect to capture faster information decay while reducing signal churn and improving the RankICIR profile.

## Insights used
- strategy_mutation]beneficial]high
- threshold_tuning]beneficial]medium
- strategy_mutation]beneficial]medium

## Concrete changes from the parent
1. **Replaced static 40-day EMA components with a 15-day adaptive EWMA structure to better capture rapid microstructure shifts.** — Long-horizon signals were too slow for modern turnover constraints; this transition prioritizes recent information while maintaining enough persistence to be rank-stable.
2. **Integrated an Amihud-style liquidity proxy (absolute return normalized by ruble turnover) as a direct multiplicative penalty on the signal.** — Replacing a simple turnover rank with an asset-specific liquidity cost proxy helps the model avoid trading in illiquid names that cause execution slippage.
3. **Implemented volatility scaling using the Parkinson range (high/low) normalized by a 20-day trailing window.** — Security-specific volatility scaling is more robust than market-wide regimes, as it dynamically scales position sizing according to the tail risk of each individual asset.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `705c935c` | 17 | evolved | -0.2422 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38bba9a5` | 16 | evolved | +0.3182 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38bba9a5.py
+++ child/705c935c.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK
+from helper import ZSCORE, RANK, REGBETA, TS_STD, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for vectorized cross-sectional computation
-    close = panel['close'].unstack('secid')
-    open_px = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Overnight Gap with Log Volume Conviction (Rank normalized)
-    vol_mean = TS_MEAN(volume, 60)
-    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
-    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
-    # Smooth with 60d EMA to capture trend while reducing churn
-    gap_signal = RANK(EMA(gap_conviction, 60))
-    
-    # 2. Intraday Price Pressure (Mean Reversion Component, Rank normalized)
-    pressure = RANK((close / (vwap + 1e-9)) - 1.0)
-    
-    # 3. Microstructure friction estimator (Corwin-Schultz, Rank normalized)
-    # Smoothed with 252-day EMA for better structural stability
-    ratio = (LOG(high / low))**2
-    beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
-    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
-    # Long horizon smoothing stabilizes the structural friction signal
-    spread_signal = RANK(EMA(spread.clip(0, 1), 252))
-    
+    # Extract primitives: use adj_close for return calculations to stay consistent with corporate actions
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    value = panel['value'].unstack('secid')
+
+    # 1. Microstructure Alpha: Fast intraday mean-reversion and overnight gap
+    # Use 15-day EWMA to prioritize recent signals while keeping noise low
+    overnight = (o / c.shift(1)) - 1.0
+    intraday = (c / o) - 1.0
+    raw_mom = EMA(overnight + intraday, 15)
+
+    # 2. Liquidity Alpha: Amihud-style proxy to dampen signal conviction in illiquid regimes
+    # Helps avoid slippage-heavy assets that increase signals turnover penalty
+    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
+    liq_filter = 1.0 / (1.0 + RANK(amihud))
+
+    # 3. Volatility Scaling: Parkinson range to isolate security-specific tail risk
+    # 20-day rolling window adjusts weight dynamically to individual asset volatility
+    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson)
+
     # 4. Composite Alpha Generation
-    # Decouple signals: use independent components with equal weights for robustness
-    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * spread_signal)
-    
-    # 5. Final normalization for cross-sectional ranking
-    # ZSCORE ensures stable downstream beta-neutral book construction
-    return ZSCORE(raw_signal)+    # Combine momentum with liquidity and volatility filters to stabilize rank
+    alpha = raw_mom * liq_filter * vol_dampener
+
+    # 5. Beta Neutralization: Isolate firm-specific return
+    # Using 60d window for stable beta estimation as per standard practice
+    beta = REGBETA(ret, mkt, 60)
+    resid = alpha - (beta.shift(1) * mkt)
+
+    # 6. Cross-sectional ranking for stable B2 construction
+    # RANK ensures the input for the orthogonal projection is decorrelated from unit/beta space
+    return RANK(resid)
```

