# Фактор `b9e1567e` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Beta-residual returns for idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Overnight gap signal: captures institutional rebalancing/news at market open
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Liquidity scaler: Amihud measure to penalize illiquid and noisy price action
    # Using a 60-bar median to align with liquidity filtering constraints
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Combined signal: Idiosyncratic momentum - gap reversal
    # The reversal component helps mitigate mean-reversion risk at the hourly level
    raw_signal = (EMA(res_ret, 20) - overnight_gap) * liquidity_scaler
    
    # Smoothing: 20-bar decaylinear to balance information persistence and execution turnover
    # Faster decay helps capture alpha decay horizon (2-5 bars)
    smoothed_alpha = DECAYLINEAR(raw_signal, 20)
    
    # Return ZSCORE to ensure robust cross-sectional ordering
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4134 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3892 | она же до штрафа за оборот |
| `rank_ic` | +0.0139 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1203 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0149 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1040 | RankICIR на окне допуска |
| `sharpe_val` | +1.8068 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1675 | Calmar там же |
| `mdd_val` | +0.4189 | максимальная просадка там же |
| `b2_sharpe` | +1.2002 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5156 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0260 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +390.3044 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9633 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7248 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `3957a3e1`

## Why this mutation
I integrated a liquidity-conditioned, overnight-aware alpha signal by combining idiosyncratic momentum with gap-reversal and Amihud liquidity scaling. This approach addresses the high turnover of the original mechanism while introducing price-volume interplay to improve style diversity and fitness.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow.
- Introduce an overnight gap component (open/close delta).
- Integrate a liquidity-conditioned, overnight-aware alpha signal.

## Concrete changes from the parent
1. **Implemented a multi-component alpha signal combining idiosyncratic trend-following with overnight gap reversal and liquidity scaling.** — Combining idiosyncratic momentum with gap-reversal captures both persistent trends and structural intraday liquidity shifts. Scaling by Amihud liquidity ensures the signal prioritizes tradable assets, reducing execution costs.
2. **Replaced the 40-bar DECAYLINEAR smoothing with a shorter 20-bar window and liquidity-based weighting.** — The original 40-bar smoothing was too slow for MOEX intraday dynamics. A faster window improves information capture, while liquidity scaling ensures the signal reflects robust price discovery.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b9e1567e` | 6 | evolved | +0.4134 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `083fe757` | 5 | evolved | +0.2099 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/083fe757.py
+++ child/b9e1567e.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, EMA, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data into wide format for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
+    # Beta-residual returns for idiosyncratic momentum
     beta = REGBETA(ret, mkt_ret, 250)
     res_ret = ret - beta.shift(1) * mkt_ret
     
-    # Amihud liquidity measure: absolute return / ruble value
-    # Smaller Amihud means more liquid, so we use inverse for scaling
-    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
+    # Overnight gap signal: captures institutional rebalancing/news at market open
+    overnight_gap = (o / SHIFT(c, 1)) - 1
+    
+    # Liquidity scaler: Amihud measure to penalize illiquid and noisy price action
+    # Using a 60-bar median to align with liquidity filtering constraints
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
     liquidity_scaler = 1.0 / (amihud + 1e-9)
     
-    # Parkinson Volatility to normalize momentum intensity
-    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
+    # Combined signal: Idiosyncratic momentum - gap reversal
+    # The reversal component helps mitigate mean-reversion risk at the hourly level
+    raw_signal = (EMA(res_ret, 20) - overnight_gap) * liquidity_scaler
     
-    # Momentum: 20-bar idiosyncratic trend, liquidity and volatility scaled
-    momentum = EMA(res_ret, 20) * vol_scaler * liquidity_scaler
+    # Smoothing: 20-bar decaylinear to balance information persistence and execution turnover
+    # Faster decay helps capture alpha decay horizon (2-5 bars)
+    smoothed_alpha = DECAYLINEAR(raw_signal, 20)
     
-    # Smoothed signal using DECAYLINEAR(40) to balance turnover and signal persistence
-    smoothed_alpha = DECAYLINEAR(momentum, 40)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+    # Return ZSCORE to ensure robust cross-sectional ordering
     return ZSCORE(smoothed_alpha)
```

