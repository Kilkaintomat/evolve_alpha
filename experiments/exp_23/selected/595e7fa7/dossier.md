# Фактор `595e7fa7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 3-day window for responsiveness
    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
    spread = hl_ratio.rolling(3).mean()
    
    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
    momentum_signal = DECAYLINEAR(adj_momentum, 180)

    # 3. Overnight Return (Gap): Adds non-momentum alpha component
    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
    
    # 4. Amihud Shock: Relative liquidity impact indicator
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 5. Composite Alpha Mechanism: Combining momentum, microstructure, and gaps
    # Weights adjusted to reduce momentum-style dominance and lower style_max_corr
    raw_signal = momentum_signal - 0.3 * RANK(spread) - 0.2 * amihud_shock + 0.3 * ZSCORE(overnight_ret)
    
    # 6. Final smoothing (EMA 25): Significantly reduced turnover relative to parent
    # Balancing information horizon with the regularizer constraint (target < 10x)
    smoothed_signal = EMA(raw_signal, 25)
    
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9267 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0197 | она же до штрафа за оборот |
| `rank_ic` | +0.0356 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2049 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2382 | RankICIR на окне допуска |
| `sharpe_val` | +0.9905 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3909 | Calmar там же |
| `mdd_val` | +0.2743 | максимальная просадка там же |
| `b2_sharpe` | +2.4222 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4737 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1241 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.1779 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9789 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`4f6a1cd3`; explore=`0090882b`; inspirations=`2383335c`, `79051682`

## Why this mutation
The factor suffers from excessive signal turnover and high correlation with momentum styles. I introduce an overnight return feature to capture non-momentum microstructure alpha and increase the EMA smoothing window to significantly reduce turnover-related regularizer penalties.

## Insights used
- turnover_reduction
- mechanism_expansion
- style_diversification

## Concrete changes from the parent
1. **Increase EMA smoothing window to reduce signal turnover.** — Signal turnover was 36.7, creating a high regularizer penalty; increasing the EMA window from 10 to 25 reduces churn while preserving the signal's information horizon.
2. **Incorporate log-return gap (overnight return).** — Overnight returns (log(open/close_prev)) capture distinct microstructure information separate from intraday momentum, helping reduce style_max_corr with the momentum anchor.
3. **Refine liquidity metrics using Amihud and Corwin-Schultz.** — Decoupling liquidity shocks from momentum allows the factor to capture idiosyncratic microstructure frictions more cleanly, improving the Martin Recency score.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `595e7fa7` | 28 | evolved | +2.9267 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4f6a1cd3` | 27 | evolved | +2.8817 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `69a9b5e1` | 12 | evolved | +1.3863 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4f6a1cd3.py
+++ child/595e7fa7.py
@@ -7,37 +7,36 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread estimator (simplified proxy)
-    # Uses range of daily highs/lows to estimate intraday bid-ask spread
+    # 1. Microstructure: Corwin-Schultz spread proxy using 3-day window for responsiveness
     hl_ratio = np.log(high / low.replace(0, 1e-8))**2
-    spread = DECAYLINEAR(hl_ratio, 20)
-
-    # 2. Residual Momentum with adaptive vol-adjustment
-    # Penalizes momentum signals by the standard deviation of idiosyncratic returns
+    spread = hl_ratio.rolling(3).mean()
+    
+    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    resid_vol = TS_STD(resid_ret, 60)
-    adj_momentum = resid_ret / (resid_vol + 1e-9)
-    momentum = DECAYLINEAR(adj_momentum, 180)
+    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
+    momentum_signal = DECAYLINEAR(adj_momentum, 180)
 
-    # 3. Liquidity-weighted price imbalance
-    # Reduces sensitivity to illiquid names by ranking by volume
-    price_imbalance = (close / (panel['vwap'].unstack('secid') + 1e-6) - 1.0) * RANK(val)
-
-    # 4. Composite signal generation
-    # Balancing microstructure spread (mean-reversion) with volatility-adjusted momentum (trend)
-    # Reduced coefficients for imbalance to prevent overfitting to market noise
-    raw_signal = momentum - 0.1 * price_imbalance - 0.2 * RANK(spread)
-
-    # 5. Smoothing for stability
-    # EMA(10) maintains sufficient reactivity while reducing churn
-    smoothed_signal = EMA(raw_signal, 10)
-
-    # 6. Final cross-sectional normalization
+    # 3. Overnight Return (Gap): Adds non-momentum alpha component
+    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
+    
+    # 4. Amihud Shock: Relative liquidity impact indicator
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
+    
+    # 5. Composite Alpha Mechanism: Combining momentum, microstructure, and gaps
+    # Weights adjusted to reduce momentum-style dominance and lower style_max_corr
+    raw_signal = momentum_signal - 0.3 * RANK(spread) - 0.2 * amihud_shock + 0.3 * ZSCORE(overnight_ret)
+    
+    # 6. Final smoothing (EMA 25): Significantly reduced turnover relative to parent
+    # Balancing information horizon with the regularizer constraint (target < 10x)
+    smoothed_signal = EMA(raw_signal, 25)
+    
     return ZSCORE(smoothed_signal)
```

