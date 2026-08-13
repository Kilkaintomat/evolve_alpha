# Фактор `1663a350` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core components for idiosyncratic and microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic Momentum: Calculate residual return using a 250-bar OLS beta
    # Beta shifted by 1 to prevent look-ahead bias in the market-neutral construction
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Non-linear transformation to emphasize directional conviction over magnitude
    # Using signed square root to prevent excessive outlier influence
    directional_alpha = np.sign(resid_ret) * np.sqrt(np.abs(resid_ret))

    # 2. Microstructure Alpha: VWAP pressure as mean-reversion proxy
    # Captures intraday divergence, a structural inefficiency in MOEX liquidity
    vwap_pressure = (close / vwap) - 1
    
    # 3. Liquidity weighting: capture sudden shocks via 20-bar relative turnover
    # This filters for high-conviction liquidity days versus stale, low-volatility days
    med_turnover = turnover.rolling(20).median()
    rel_vol = turnover / (med_turnover + 1e-9)

    # Combine the mechanisms: align idiosyncratic alpha with microstructure pressure
    # Interaction weighted by relative volume to focus on high-conviction participation
    raw_signal = directional_alpha * vwap_pressure * rel_vol
    
    # 4. Temporal decay: Reduce smoothing window to 30 bars to improve responsiveness
    # This mitigates the excessive lag of the previous 63-bar smoothing
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 5. Final cross-sectional rank normalization
    # Produces a stable cross-sectional order for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1713 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0807 | она же до штрафа за оборот |
| `rank_ic` | -0.0055 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.1551 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1854 | RankICIR на окне допуска |
| `sharpe_val` | +0.3684 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4744 | Calmar там же |
| `mdd_val` | +0.4564 | максимальная просадка там же |
| `b2_sharpe` | +0.2490 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0333 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0714 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.2423 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9687 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9898 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2e6f93a0`; explore=`73d7e15d`; inspirations=`b60bb413`, `c7d3116c`

## Why this mutation
The signal was improved by introducing a liquidity-aware non-linear interaction with price pressure to replace the stale additive momentum components. By applying a signed power transformation to the residualized returns and scaling with rolling turnover, we target both the turnover regularizer penalty and the saturation of rank information observed in previous iterations.

## Insights used
- [strategy_mutation][beneficial][high]
- [normalization_refinement][beneficial][medium]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Implemented a non-linear signal construction using sign(resid_ret) * sqrt(abs(resid_ret)) to enhance directional alpha capture.** — This transformation amplifies the impact of smaller residual movements while tempering outliers, preventing the signal from being dominated by extreme price spikes that typically lack persistence.
2. **Integrated 20-day rolling turnover ratio (turnover / median turnover) as a confidence weight for the microstructure signal.** — Using a short-term relative turnover metric captures sudden liquidity shocks rather than static ADV, allowing the factor to abstain or down-weight names during low-conviction regimes.
3. **Reduced DECAYLINEAR smoothing window to 30 bars to increase signal responsiveness.** — The previous 63-bar window was overly sluggish; 30 bars balances the need for lower turnover costs with the requirement for meaningful alpha capture over institutional cycles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1663a350` | 6 | evolved | -3.1713 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2e6f93a0.py
+++ child/1663a350.py
@@ -1,36 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, CORR, DECAYLINEAR, RANK
+from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume for microstructure analysis
+    # Unpack core components for idiosyncratic and microstructure analysis
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
-    vol = panel['volume'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Idiosyncratic Momentum: Calculate residual return using a 250-bar OLS beta
+    # Beta shifted by 1 to prevent look-ahead bias in the market-neutral construction
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 1. Flow component: capture institutional participation via return-volume correlation
-    ret = close.pct_change()
-    flow = CORR(ret, vol, 30) # 30-day window to balance persistence and responsiveness
+    # Non-linear transformation to emphasize directional conviction over magnitude
+    # Using signed square root to prevent excessive outlier influence
+    directional_alpha = np.sign(resid_ret) * np.sqrt(np.abs(resid_ret))
+
+    # 2. Microstructure Alpha: VWAP pressure as mean-reversion proxy
+    # Captures intraday divergence, a structural inefficiency in MOEX liquidity
+    vwap_pressure = (close / vwap) - 1
     
-    # 2. Information gap: capture overnight sentiment shift
-    # This adds a unique mechanism not found in pure intraday flow models
-    gap = (open_p / prev_close) - 1
+    # 3. Liquidity weighting: capture sudden shocks via 20-bar relative turnover
+    # This filters for high-conviction liquidity days versus stale, low-volatility days
+    med_turnover = turnover.rolling(20).median()
+    rel_vol = turnover / (med_turnover + 1e-9)
+
+    # Combine the mechanisms: align idiosyncratic alpha with microstructure pressure
+    # Interaction weighted by relative volume to focus on high-conviction participation
+    raw_signal = directional_alpha * vwap_pressure * rel_vol
     
-    # 3. Volatility normalization: use Parkinson range to weigh by intraday friction
-    # Parkinson range is a more robust estimator of daily dispersion than std
-    log_range = (np.log(high / low)**2) / (4 * np.log(2))
-    vol_adj = log_range.rolling(20).mean().pow(0.5)
+    # 4. Temporal decay: Reduce smoothing window to 30 bars to improve responsiveness
+    # This mitigates the excessive lag of the previous 63-bar smoothing
+    smoothed = DECAYLINEAR(raw_signal, 30)
     
-    # 4. Composite signal creation: blend flow and overnight gap, normalized by vol
-    raw_signal = (flow + gap) / (vol_adj + 1e-6)
-    
-    # 5. Temporal decay: use DECAYLINEAR to improve RankICIR and reduce turnover costs
-    # A 63-bar window balances signal durability and the required decay horizon
-    smoothed = DECAYLINEAR(raw_signal, 63)
-    
-    # Final cross-sectional normalization for the beta-neutral projection subspace
+    # 5. Final cross-sectional rank normalization
+    # Produces a stable cross-sectional order for the beta-neutral book projection
     return ZSCORE(RANK(smoothed))
```

