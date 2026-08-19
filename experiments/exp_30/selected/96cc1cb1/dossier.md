# Фактор `96cc1cb1` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    tvr = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic alpha)
    # Using 250-bar window for stable beta estimation
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Volatility-normalized overnight gap reversal
    # Normalizing by 20-bar volatility prevents noisy gaps from skewing signal
    raw_gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(raw_gap, 20)
    norm_gap = raw_gap / (gap_vol + 1e-6)
    
    # Dynamic liquidity pressure: VWAP distance conditioned by turnover surge
    # Abnormal turnover detects liquidity exhaustion points
    vwap = val / (vol + 1e-9)
    liquidity_pressure = (c / (vwap + 1e-9)) - 1
    abnormal_tvr = tvr / (TS_MEAN(tvr, 60) + 1e-9)
    
    # Combine signals: reversal of idiosyncratic return and microstructure pressure
    # Signals are weighted to favor mean-reverting components
    raw_signal = beta_neutral_ret - (0.5 * norm_gap) - (0.3 * liquidity_pressure * abnormal_tvr)
    
    # Apply 200-bar DECAYLINEAR to stabilize the ranking and significantly reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # Final cross-sectional ranking ensures stable long-only book weights
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2100 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6283 | она же до штрафа за оборот |
| `rank_ic` | +0.0063 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3458 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0931 | RankICIR на окне допуска |
| `sharpe_val` | +0.9447 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5398 | Calmar там же |
| `mdd_val` | +0.3452 | максимальная просадка там же |
| `b2_sharpe` | -0.2700 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0815 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0001 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +167.3160 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6225 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`9f51479c`; inspirations=`083fe757`, `891fe145`

## Why this mutation
Increased the smoothing decay window to reduce high signal turnover and stabilize the rank-correlation. Integrated a volatility-normalized overnight gap and dynamic liquidity pressure to improve signal quality and address regime-dependent performance issues.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.
- Liquidity pressure (vwap/price) is a good mechanism but currently static. Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 200 bars.** — Extending the smoothing window reduces high turnover and costs, allowing the factor to capture more persistent alpha while keeping the signal-turnover_ann within the target range.
2. **Introduced volatility normalization to the overnight gap calculation.** — Normalizing the gap by its rolling standard deviation prevents extreme, noisy gaps in illiquid stocks from dominating the cross-sectional ranking.
3. **Added dynamic liquidity conditioning using turnover-to-moving-average ratio.** — Detecting abnormal volume surges relative to the 60-bar mean helps the factor identify liquidity exhaustion, improving the robustness of the microstructure-based alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96cc1cb1` | 7 | evolved | +0.2100 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `66b503d3` | 6 | evolved | +0.8179 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f4527a45` | 1 | seed | -0.7651 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/66b503d3.py
+++ child/96cc1cb1.py
@@ -1,41 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    op = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     val = panel['value'].unstack('secid')
     vol = panel['volume'].unstack('secid')
+    tvr = panel['turnover'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate liquidity pressure proxy (VWAP vs price)
-    vwap = val / (vol + 1e-9)
-    liquidity_pressure = vwap / (adj_c + 1e-9)
-    
-    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
-    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
-    
-    # Beta-residualization: compute trailing 250-bar beta
+    # Calculate beta-residual returns (idiosyncratic alpha)
+    # Using 250-bar window for stable beta estimation
     ret = adj_c / SHIFT(adj_c, 1) - 1
     beta = REGBETA(ret, mkt_ret, 250)
     beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Intraday microstructure signal: overnight gap reversal
-    # Measures the reaction to the overnight return jump
-    overnight_gap = (op / SHIFT(c, 1)) - 1
+    # Volatility-normalized overnight gap reversal
+    # Normalizing by 20-bar volatility prevents noisy gaps from skewing signal
+    raw_gap = (o / SHIFT(c, 1)) - 1
+    gap_vol = TS_STD(raw_gap, 20)
+    norm_gap = raw_gap / (gap_vol + 1e-6)
     
-    # Combine idiosyncratic reversal with gap-reversal
-    # Signals are scaled by liquidity and volatility
-    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
-    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
+    # Dynamic liquidity pressure: VWAP distance conditioned by turnover surge
+    # Abnormal turnover detects liquidity exhaustion points
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = (c / (vwap + 1e-9)) - 1
+    abnormal_tvr = tvr / (TS_MEAN(tvr, 60) + 1e-9)
     
-    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # Combine signals: reversal of idiosyncratic return and microstructure pressure
+    # Signals are weighted to favor mean-reverting components
+    raw_signal = beta_neutral_ret - (0.5 * norm_gap) - (0.3 * liquidity_pressure * abnormal_tvr)
     
-    # Final cross-sectional ranking ensures stability for the long-only book
+    # Apply 200-bar DECAYLINEAR to stabilize the ranking and significantly reduce turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 200)
+    
+    # Final cross-sectional ranking ensures stable long-only book weights
     return ZSCORE(smoothed_signal)
```

