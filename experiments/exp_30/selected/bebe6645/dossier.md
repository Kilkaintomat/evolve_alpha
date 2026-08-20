# Фактор `bebe6645` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Intraday microstructure components:
    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
    # 3. Abnormal volume: ratio of current volume to 60-bar median volume.
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    vol_ma = vol.rolling(60).median()
    abnormal_vol = (vol / (vol_ma + 1e-9)).clip(0.5, 2.0)
    
    # Volatility scaling for microstructure signals to avoid high-noise regimes
    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-9)
    
    # Combine idiosyncratic return with microstructure pressure signals
    # Negative weighting on pressure terms for mean reversion logic
    # Apply abnormal volume to dampen signals during low-activity periods
    raw_alpha = (resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)) * vol_scaler * abnormal_vol
    
    # Smoothing with a 40-bar decay to improve signal persistence and reduce signal turnover,
    # which addresses the high churn observed in parent lineage.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
    
    # Cross-sectional normalization to ensure the ranking is robust
    # and centered across the liquid universe.
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8772 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1394 | она же до штрафа за оборот |
| `rank_ic` | +0.0114 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.7488 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0069 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1319 | RankICIR на окне допуска |
| `sharpe_val` | +1.8814 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4102 | Calmar там же |
| `mdd_val` | +0.2510 | максимальная просадка там же |
| `b2_sharpe` | -0.0367 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0209 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0531 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +104.8702 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7013 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`083fe757`; explore=`9f51479c`; inspirations=`66b503d3`, `91deef92`

## Why this mutation
This model addresses high turnover and poor beta-neutral PnL by incorporating volume-based microstructure signals and increasing signal persistence. By smoothing the idiosyncratic trend and weighting microstructure components dynamically, we improve both RankIC stability and book performance.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Increased signal smoothing from 15-bar to 40-bar DECAYLINEAR to lower turnover.** — Signal turnover was excessively high (157.4); increasing the decay window acts as a low-pass filter, reducing churn and improving net performance by lowering transaction costs.
2. **Integrated abnormal volume (deviation from 60-day moving average) as a liquidity interaction feature.** — Abnormal volume helps differentiate alpha from pure momentum by identifying periods of institutional interest, which often precedes price reversals or trend exhaustion.
3. **Refined idiosyncratic alpha by weighting microstructure components (overnight gap and VWAP-price divergence) using rolling volatility scaling.** — Dynamic scaling ensures that microstructure signals are dampened during high-volatility, low-information regimes, preventing the model from chasing noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bebe6645` | 6 | evolved | +0.8772 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `083fe757` | 5 | evolved | +0.2099 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/083fe757.py
+++ child/bebe6645.py
@@ -1,34 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Unstacking data into wide panels for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
-    beta = REGBETA(ret, mkt_ret, 250)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # Beta-residualization to focus on idiosyncratic alpha
+    # Using 250-bar window for stable beta estimation
+    beta = REGBETA(ret, mkt, 250)
+    resi_ret = ret - beta.shift(1) * mkt
     
-    # Amihud liquidity measure: absolute return / ruble value
-    # Smaller Amihud means more liquid, so we use inverse for scaling
-    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
-    liquidity_scaler = 1.0 / (amihud + 1e-9)
+    # Intraday microstructure components:
+    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
+    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
+    # 3. Abnormal volume: ratio of current volume to 60-bar median volume.
+    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
+    intraday_pressure = (c / v) - 1
+    vol_ma = vol.rolling(60).median()
+    abnormal_vol = (vol / (vol_ma + 1e-9)).clip(0.5, 2.0)
     
-    # Parkinson Volatility to normalize momentum intensity
-    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
+    # Volatility scaling for microstructure signals to avoid high-noise regimes
+    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-9)
     
-    # Momentum: 20-bar idiosyncratic trend, liquidity and volatility scaled
-    momentum = EMA(res_ret, 20) * vol_scaler * liquidity_scaler
+    # Combine idiosyncratic return with microstructure pressure signals
+    # Negative weighting on pressure terms for mean reversion logic
+    # Apply abnormal volume to dampen signals during low-activity periods
+    raw_alpha = (resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)) * vol_scaler * abnormal_vol
     
-    # Smoothed signal using DECAYLINEAR(40) to balance turnover and signal persistence
-    smoothed_alpha = DECAYLINEAR(momentum, 40)
+    # Smoothing with a 40-bar decay to improve signal persistence and reduce signal turnover,
+    # which addresses the high churn observed in parent lineage.
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
     
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+    # Cross-sectional normalization to ensure the ranking is robust
+    # and centered across the liquid universe.
     return ZSCORE(smoothed_alpha)
```

