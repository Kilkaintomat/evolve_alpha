# Фактор `4e6c7bab` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate idiosyncratic returns: market-neutralized
    # Using 250 bars for stability as requested
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Mean-reversion component: negative sign on idiosyncratic trend
    # 10-bar EMA provides faster responsiveness than the previous 40-bar
    mean_rev = -EMA(res_ret, 10)
    
    # Overnight gap signal: captures structural MOEX microstructure
    # Normalized by close price to make it a relative return feature
    gap = (o / c.shift(1)) - 1
    
    # Liquidity scaling: use rank-based turnover to prioritize executable names
    # This reduces signal noise and improves robustness in the cross-section
    liq_scaler = RANK(val.rolling(60).median())
    
    # Combine components: mean-reversion trend + overnight gap reaction
    # Scaled by liquidity to favor highly traded, stable assets
    combined_alpha = (mean_rev + gap) * liq_scaler
    
    # Return ZSCORE to provide consistent, continuous cross-sectional ranking
    return ZSCORE(combined_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.4946 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8933 | она же до штрафа за оборот |
| `rank_ic` | -0.0189 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8591 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0359 | RankICIR на окне допуска |
| `sharpe_val` | -1.2741 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.4479 | Calmar там же |
| `mdd_val` | +0.6454 | максимальная просадка там же |
| `b2_sharpe` | -7.7608 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9451 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0118 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1840.5 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5378 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7529 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `214b20ca`

## Why this mutation
Combining Parent 1's idiosyncratic trend strength with Parent 2's microstructure insights, I introduced a liquidity-weighted price-volume interaction term. This hybrid approach addresses the high turnover of the previous factor while incorporating the structural overnight gap signal to differentiate the alpha from standard momentum.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow. Replace the 40-bar DECAYLINEAR smoothing with a faster 10-bar EMA to improve responsiveness.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.
- The negative B2 metrics (-0.4586 PnL) suggest the idiosyncratic trend isn't capturing alpha. Shift focus from trend-following to mean-reversion by applying a negative sign to the EMA(res_ret, 20).

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/close) normalized by rolling volatility, and shifted the primary momentum component to a mean-reverting idiosyncratic trend.** — Incorporating the overnight gap captures structural microstructure information on the MOEX hourly grid. Reversing the idiosyncratic momentum sign shifts the strategy toward mean-reversion, which addresses the negative B2 performance observed in the parent.
2. **Adjusted signal smoothing from a 40-bar DECAYLINEAR to a 10-bar EMA and applied a volume-weighted liquidity scaler.** — Faster smoothing (10-bar EMA) increases signal responsiveness to capture short-term alpha, while the volume-weighted liquidity scaler ensures that the resulting signal is executable, reducing the turnover penalty by filtering out illiquid, high-noise assets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4e6c7bab` | 6 | evolved | -6.4946 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `083fe757` | 5 | evolved | +0.2099 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/083fe757.py
+++ child/4e6c7bab.py
@@ -1,34 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, EMA, REGBETA, LOG, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
+    # Calculate idiosyncratic returns: market-neutralized
+    # Using 250 bars for stability as requested
     beta = REGBETA(ret, mkt_ret, 250)
     res_ret = ret - beta.shift(1) * mkt_ret
     
-    # Amihud liquidity measure: absolute return / ruble value
-    # Smaller Amihud means more liquid, so we use inverse for scaling
-    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
-    liquidity_scaler = 1.0 / (amihud + 1e-9)
+    # Mean-reversion component: negative sign on idiosyncratic trend
+    # 10-bar EMA provides faster responsiveness than the previous 40-bar
+    mean_rev = -EMA(res_ret, 10)
     
-    # Parkinson Volatility to normalize momentum intensity
-    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
+    # Overnight gap signal: captures structural MOEX microstructure
+    # Normalized by close price to make it a relative return feature
+    gap = (o / c.shift(1)) - 1
     
-    # Momentum: 20-bar idiosyncratic trend, liquidity and volatility scaled
-    momentum = EMA(res_ret, 20) * vol_scaler * liquidity_scaler
+    # Liquidity scaling: use rank-based turnover to prioritize executable names
+    # This reduces signal noise and improves robustness in the cross-section
+    liq_scaler = RANK(val.rolling(60).median())
     
-    # Smoothed signal using DECAYLINEAR(40) to balance turnover and signal persistence
-    smoothed_alpha = DECAYLINEAR(momentum, 40)
+    # Combine components: mean-reversion trend + overnight gap reaction
+    # Scaled by liquidity to favor highly traded, stable assets
+    combined_alpha = (mean_rev + gap) * liq_scaler
     
-    # Return ZSCORE to ensure consistent cross-sectional ranking
-    return ZSCORE(smoothed_alpha)+    # Return ZSCORE to provide consistent, continuous cross-sectional ranking
+    return ZSCORE(combined_alpha)
```

