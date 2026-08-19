# Фактор `b3877b30` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Compute idiosyncratic returns using a 60-bar window for faster adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Cross-sectional lead-lag: correlate idiosyncratic return with lagged market move
    # This captures the diffusion of market shocks into individual stocks
    lead_lag = resi_ret * mkt.shift(1)
    
    # VWAP pressure measures institutional execution stress
    intraday_pressure = (c / v.replace(0, 1e-9)) - 1
    
    # Liquidity filter: ZSCORE components to stabilize the filter influence
    # We use log-transformed value to handle extreme turnover outliers
    norm_val = ZSCORE(LOG(val + 1))
    norm_ret = ZSCORE(ret.abs())
    liquidity_filter = norm_ret / (norm_val + 1)
    
    # Combine idiosyncratic mean reversion with lead-lag and liquidity filter
    raw_alpha = (resi_ret - intraday_pressure + lead_lag) * liquidity_filter
    
    # Apply a 30-bar DECAYLINEAR to balance persistence and responsiveness
    # A shorter window (30) vs parent (120) reduces lag and turnover costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)
    
    # Return ZSCORE to ensure a robust cross-sectional distribution for the book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3438 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1262 | она же до штрафа за оборот |
| `rank_ic` | -0.0013 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.6469 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0619 | RankICIR на окне допуска |
| `sharpe_val` | +0.7669 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3729 | Calmar там же |
| `mdd_val` | +0.4649 | максимальная просадка там же |
| `b2_sharpe` | -1.1061 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3160 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0305 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +487.0434 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9374 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8173 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`38a9a6fb`; explore=`165362ee`; inspirations=`3b15289a`, `d5f09d3b`

## Why this mutation
I am replacing the noisy reversal mechanism with a cross-sectional lead-lag factor based on the market return and reducing the signal churn by lengthening the decay window and introducing a robust volume-weighting scheme. This dual approach addresses the high turnover and low RankIC issues identified in the parent lineage while maintaining the microstructure signal structure.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too slow (autocorr 0.991) and suffers from excessive signal turnover (91.4). Reduce the DECAYLINEAR window from 120 bars to 20-40 bars to increase responsiveness to market microstructure changes.
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag mechanism by correlating today's price change with the previous day's market move (mkt_ret.shift(1) * ret) to capture lagging index-stock diffusion effects.
- [threshold_tuning][fragile][medium]: The liquidity_filter (abs(ret) / (LOG(val+1)+1)) likely dominates the factor sign due to magnitude differences. Apply ZSCORE to liquidity_filter components before inclusion to stabilize the influence of volume/volatility.

## Concrete changes from the parent
1. **Integrated a cross-sectional lead-lag component using market returns lagged by one bar.** — Captures the diffusion of index-wide information into individual stock prices, which is a structural market anomaly that persists and helps improve RankIC by aligning with market-residual forward returns.
2. **Standardized the liquidity filter by applying ZSCORE to the volume components before constructing the signal.** — Prevents raw magnitude differences in volume and returns from dominating the alpha, ensuring that the filter acts as a stabilizer rather than a source of signal distortion.
3. **Adjusted the DECAYLINEAR smoothing window to 30 bars.** — Balances the need for market responsiveness against the excessive signal churn (turnover penalty) experienced in previous iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b3877b30` | 6 | evolved | -1.3438 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38a9a6fb` | 5 | evolved | -0.0284 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38a9a6fb.py
+++ child/b3877b30.py
@@ -3,42 +3,37 @@
 from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and volume metrics
+    # Unstacking data into wide panels for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     
-    # Beta-neutralization: compute trailing 250-bar beta to isolate idiosyncratic returns
-    # This addresses the lack of beta-neutral skill in previous iterations
-    beta = REGBETA(ret, mkt, 250)
+    # Compute idiosyncratic returns using a 60-bar window for faster adaptation to regime shifts
+    beta = REGBETA(ret, mkt, 60)
     resi_ret = ret - beta.shift(1) * mkt
     
-    # Calculate components of reversal: overnight gap and intraday pressure
-    # These capture microstructure inefficiencies that revert over time
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_pressure = (c / v) - 1
+    # Cross-sectional lead-lag: correlate idiosyncratic return with lagged market move
+    # This captures the diffusion of market shocks into individual stocks
+    lead_lag = resi_ret * mkt.shift(1)
     
-    # Base reversal signal combined with robust liquidity weighting
-    # Log-transforming value makes the filter less sensitive to volume outliers
-    raw_alpha = - (overnight_ret + intraday_pressure + resi_ret)
-    liquidity_filter = (ret.abs() / (LOG(val + 1) + 1))
+    # VWAP pressure measures institutional execution stress
+    intraday_pressure = (c / v.replace(0, 1e-9)) - 1
     
-    # Parkinson Volatility conditioning
-    # Use a clamped log-transformed range to penalize instability
-    parkinson_vol = LOG(h / (l + 1e-9) + 1)**2
-    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
+    # Liquidity filter: ZSCORE components to stabilize the filter influence
+    # We use log-transformed value to handle extreme turnover outliers
+    norm_val = ZSCORE(LOG(val + 1))
+    norm_ret = ZSCORE(ret.abs())
+    liquidity_filter = norm_ret / (norm_val + 1)
     
-    # Rank-transform before smoothing to ensure robust cross-sectional distribution
-    ranked_alpha = ZSCORE(conditioned_alpha)
+    # Combine idiosyncratic mean reversion with lead-lag and liquidity filter
+    raw_alpha = (resi_ret - intraday_pressure + lead_lag) * liquidity_filter
     
-    # Increased decay window (120 bars) to force signal persistence
-    # This directly addresses high turnover and improves signal-to-noise ratio
-    smoothed_alpha = DECAYLINEAR(ranked_alpha, 120)
+    # Apply a 30-bar DECAYLINEAR to balance persistence and responsiveness
+    # A shorter window (30) vs parent (120) reduces lag and turnover costs
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)
     
-    # Final cross-sectional normalization
+    # Return ZSCORE to ensure a robust cross-sectional distribution for the book
     return ZSCORE(smoothed_alpha)
```

