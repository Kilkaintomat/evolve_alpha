# Фактор `0029eb19` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residualized daily returns to capture specific alpha
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud-style illiquidity proxy to filter for noise-driven price moves
    # High values indicate price moves with low turnover, often noise
    amihud = (beta_neutral_ret.abs() / (val + 1e-9)).rolling(20).mean()
    
    # Overnight gap signal: captures sentiment dislocations
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Intraday momentum leg: captures persistent intraday trends
    intraday_mom = (c / op) - 1
    
    # Combine: reversal of overnight gap conditioned by illiquidity
    # We emphasize names where sentiment-driven gaps decouple from fundamentals
    raw_signal = -1.0 * overnight_gap / (amihud + 1e-9) + intraday_mom
    
    # Apply DECAYLINEAR smoothing (90 bars) to enforce persistence
    # Optimized to balance responsiveness and signal turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4337 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1518 | она же до штрафа за оборот |
| `rank_ic` | +0.0015 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3977 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0941 | RankICIR на окне допуска |
| `sharpe_val` | +0.3509 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1193 | Calmar там же |
| `mdd_val` | +0.4554 | максимальная просадка там же |
| `b2_sharpe` | +0.6251 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1917 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0133 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +234.2166 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9839 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6902 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`62137944`; explore=`a95cdd40`; inspirations=`ebbd9cde`, `48bc6f91`

## Why this mutation
I am combining the high-performing idiosyncratic reversal mechanism from the Parent 1 lineage with the liquidity-pressure insights suggested by the exploration of Parent 2. By replacing the high-churn TS_CORR with an Amihud-based liquidity measure and applying a decay-smoothed reversal signal, I expect to maintain the stability found in successful variants while adding a fresh cross-sectional factor based on microstructure.

## Insights used
- Factor autocorrelation is 0.999, indicating extreme signal staleness. While this avoids turnover penalties, it limits responsiveness. Mutation should reduce the DECAYLINEAR window from 180 to 60-90 bars to improve RankIC.
- Implement an Amihud illiquidity measure (abs(ret)/value) or volume-weighted price pressure (vwap vs close) to replace the current price-volume correlation.
- The overnight gap signal (op/c_lag1) is often noisy. Combine it with an intraday momentum term (close/open) to distinguish between overnight sentiment shifts and intraday liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure (abs(ret)/value) to filter out noise, combined with an intraday momentum/overnight gap interaction.** — This replaces the high-churn price-volume correlation. It targets stock-specific liquidity and sentiment, leading to more robust alpha than simple price-volume correlations.
2. **Reduced the smoothing window from 180 to 90 bars while maintaining DECAYLINEAR persistence.** — This balances the need for low turnover (to minimize penalties) with the need for signal responsiveness to capture short-term intraday anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0029eb19` | 8 | evolved | -0.4337 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `62137944` | 7 | evolved | +1.0018 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9f51479c` | 4 | evolved | +0.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/62137944.py
+++ child/0029eb19.py
@@ -1,48 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
+    c = panel['close'].unstack('secid')
     op = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # Calculate liquidity pressure proxy (VWAP vs price)
-    vwap = val / (vol + 1e-9)
-    liquidity_pressure = vwap / (adj_c + 1e-9)
     
-    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
-    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
-    
-    # Beta-residualization: compute trailing 250-bar beta
+    # Calculate beta-residualized daily returns to capture specific alpha
     ret = adj_c / SHIFT(adj_c, 1) - 1
     beta = REGBETA(ret, mkt_ret, 250)
     beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Intraday microstructure signal: overnight gap reversal
+    # Amihud-style illiquidity proxy to filter for noise-driven price moves
+    # High values indicate price moves with low turnover, often noise
+    amihud = (beta_neutral_ret.abs() / (val + 1e-9)).rolling(20).mean()
+    
+    # Overnight gap signal: captures sentiment dislocations
     overnight_gap = (op / SHIFT(c, 1)) - 1
     
-    # Combine idiosyncratic reversal with gap-reversal
-    # Signals are scaled by liquidity and volatility to normalize contribution
-    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
-    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
+    # Intraday momentum leg: captures persistent intraday trends
+    intraday_mom = (c / op) - 1
     
-    # Apply regime-switching bias using USDRUB trend to adjust for macro sensitivity
-    # This helps modulate signal strength based on FX volatility environments
-    usdrub_trend = (usdrub / SHIFT(usdrub, 20)) - 1
-    regime_bias = (usdrub_trend.abs() > 0.01).astype(float)
-    raw_signal = raw_signal * (1 + regime_bias)
+    # Combine: reversal of overnight gap conditioned by illiquidity
+    # We emphasize names where sentiment-driven gaps decouple from fundamentals
+    raw_signal = -1.0 * overnight_gap / (amihud + 1e-9) + intraday_mom
     
-    # Apply longer DECAYLINEAR to enforce persistence and reduce churn
-    # 180-bar window provides significant stability against turnover penalties
-    smoothed_signal = DECAYLINEAR(raw_signal, 180)
+    # Apply DECAYLINEAR smoothing (90 bars) to enforce persistence
+    # Optimized to balance responsiveness and signal turnover costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
     
     # Final cross-sectional ranking ensures stability for the long-only book
     return ZSCORE(smoothed_signal)
```

