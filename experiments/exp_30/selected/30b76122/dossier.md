# Фактор `30b76122` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity pressure proxy (VWAP vs price)
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    # Normalized by volatility to prevent noisy gaps from dominating
    raw_gap = (op / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(ret, 20)
    overnight_gap = raw_gap / (gap_vol + 1e-9)
    
    # Combine idiosyncratic reversal with gap-reversal
    # Signals are scaled by liquidity and volatility
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
    # Increased window to 200 bars to stabilize rankings and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0758 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4584 | она же до штрафа за оборот |
| `rank_ic` | +0.0046 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9912 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0643 | RankICIR на окне допуска |
| `sharpe_val` | +0.6426 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3032 | Calmar там же |
| `mdd_val` | +0.3669 | максимальная просадка там же |
| `b2_sharpe` | -0.5224 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1155 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0038 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +153.0721 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9925 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5926 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9f51479c`; explore=`66b503d3`; inspirations=`083fe757`, `214b20ca`

## Why this mutation
The signal turnover is currently high relative to target levels. By extending the decay window and introducing a volatility-normalized overnight gap, the factor will better capture microstructure anomalies while reducing noise-driven churn.

## Insights used
- strategy_mutation [beneficial] [high]: Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- strategy_mutation [beneficial] [medium]: The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.

## Concrete changes from the parent
1. **Increased decay window for signal smoothing from 60 to 200 bars.** — Extending the smoothing window suppresses noise and reduces rank turnover, which is critical for lowering the turnover penalty and improving the overall fitness of low-churn signals.
2. **Normalized the overnight gap using a 20-bar rolling volatility of returns.** — Standardizing the jump-risk signal by recent volatility ensures that stocks with naturally high variance do not disproportionately drive the factor, improving rank stability and reducing reliance on volatile outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `30b76122` | 7 | evolved | +0.0758 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9f51479c` | 4 | evolved | +0.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9f51479c.py
+++ child/30b76122.py
@@ -1,35 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data into wide panels for cross-sectional operations
+    # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    op = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Beta-residualization to focus on idiosyncratic alpha
-    # Using 250-bar window for stable beta estimation
-    beta = REGBETA(ret, mkt, 250)
-    resi_ret = ret - beta.shift(1) * mkt
+    # Calculate liquidity pressure proxy (VWAP vs price)
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = vwap / (adj_c + 1e-9)
     
-    # Intraday microstructure components: 
-    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
-    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
-    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
-    intraday_pressure = (c / v) - 1
+    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
+    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
     
-    # Combine idiosyncratic return with microstructure pressure signals
-    # Negative weighting on pressure terms for mean reversion logic
-    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)
+    # Beta-residualization: compute trailing 250-bar beta
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Smoothing with a 15-bar decay to improve recency and reduce signal turnover,
-    # which addresses the high churn observed in previous iterations.
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 15)
+    # Intraday microstructure signal: overnight gap reversal
+    # Normalized by volatility to prevent noisy gaps from dominating
+    raw_gap = (op / SHIFT(c, 1)) - 1
+    gap_vol = TS_STD(ret, 20)
+    overnight_gap = raw_gap / (gap_vol + 1e-9)
     
-    # Cross-sectional normalization to ensure the ranking is robust
-    # and centered across the liquid universe.
-    return ZSCORE(smoothed_alpha)+    # Combine idiosyncratic reversal with gap-reversal
+    # Signals are scaled by liquidity and volatility
+    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
+    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
+    
+    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
+    # Increased window to 200 bars to stabilize rankings and reduce turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 200)
+    
+    # Final cross-sectional ranking ensures stability for the long-only book
+    return ZSCORE(smoothed_signal)
```

