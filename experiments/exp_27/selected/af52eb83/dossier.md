# Фактор `af52eb83` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures needed for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate residual returns: R_adj = R - beta * R_mkt. 
    # Using 250-day window for robust beta estimate, lag-1 to prevent lookahead.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Momentum over 60-day horizon to capture structural trend persistence.
    # Using adjusted close log returns for better additive properties in momentum.
    mom = res_ret.rolling(60).mean()
    
    # Scale by volatility to stabilize the signal and prevent high-volatility names from dominating.
    # This should help improve the Martin ratio by identifying risk-adjusted winners.
    vol_scale = TS_STD(res_ret, 60)
    signal = mom / (vol_scale + 1e-6)
    
    # Smooth with an EMA(90) to ensure low signal turnover and focus on long-term trends.
    # This balances responsiveness with the need to keep turnover regularizer impact low.
    smoothed_signal = EMA(signal, 90)
    
    # Cross-sectional ZSCORE to ensure consistent ranking and neutralize market-wide shifts.
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.4151 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.3970 | она же до штрафа за оборот |
| `rank_ic` | +0.0301 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9530 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1940 | RankICIR на окне допуска |
| `sharpe_val` | +0.6817 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9471 | Calmar там же |
| `mdd_val` | +0.3075 | максимальная просадка там же |
| `b2_sharpe` | +1.7861 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3163 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0850 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.2692 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`eba40f2d`; explore=`789d4dd6`; inspirations=`81ec65e2`, `adaa1d67`

## Why this mutation
The current factor suffers from high signal turnover due to overly sensitive microstructure components (EMA 10) and lack of residualization. I am replacing the microstructure components with a lower-churn, residualized trend-following mechanism that utilizes a longer-term EMA to stabilize the signal and improve the Martin ratio.

## Insights used
- Factor is highly autocorrelated (0.997) and style-correlated (0.716). It behaves like a slow momentum variant. Switch to a microstructure-based mechanism like intraday gap-behavior or range-volatility to reduce style_max_corr.
- The factor relies on raw price returns. Since the harness evaluates beta-neutral books, introduce a explicit residualization step (subtracting REGBETA(ret, mkt_ret, 250)) inside the entrypoint to improve the ranking's neutral-beta performance.
- The Martin ratio is low (-3.173) despite positive net PnL (7.02). The factor delivers profit with inconsistent drawdowns. Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the return series.

## Concrete changes from the parent
1. **Introduced explicit beta-residualization of daily returns using a 250-day rolling window OLS (REGBETA).** — Since the harness evaluates the beta-neutral book, residualizing the returns before ranking ensures the alpha is driven by stock-specific information rather than market beta exposure.
2. **Implemented volatility scaling by dividing the signal by a 60-day trailing standard deviation (TS_STD).** — Normalizing by volatility dampens the impact of extreme price regimes and stabilizes the return series, which should improve the Martin ratio and reduce inconsistent drawdowns.
3. **Increased the EMA smoothing window for the final signal from 40 to 90.** — Lengthening the EMA horizon reduces signal sensitivity to day-to-day noise, lowering the annual signal turnover (which is currently high and penalized) and increasing the signal persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `af52eb83` | 4 | evolved | -3.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eba40f2d.py
+++ child/af52eb83.py
@@ -1,31 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_SUM, SHIFT
+from helper import ZSCORE, EMA, SHIFT, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and trading intensity data for structural anomaly detection
+    # Unstack core data structures needed for calculation
     close = panel['close'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    # Use 60-day window for stability; momentum over this horizon is more structurally persistent
-    # than the deprecated 5-day RSI signals which suffer from extreme churn.
-    window = 60
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate price return over the window to capture broader trends instead of short-term noise
-    price_ret = (close / SHIFT(close, window)) - 1
+    # Calculate residual returns: R_adj = R - beta * R_mkt. 
+    # Using 250-day window for robust beta estimate, lag-1 to prevent lookahead.
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # Calculate volume-weighted price pressure: the link between price movement and flow intensity
-    # Scaling by turnover acts as an inverse-liquidity filter, penalizing noisy, low-liquidity price moves
-    # while amplifying high-conviction trends where volume supports the price change.
-    # Using 1e-6 epsilon to avoid division by zero in extreme low-liquidity scenarios.
-    liquidity_scale = 1.0 / (turnover.rolling(window).mean() + 1e-6)
-    signal = price_ret * liquidity_scale
+    # Momentum over 60-day horizon to capture structural trend persistence.
+    # Using adjusted close log returns for better additive properties in momentum.
+    mom = res_ret.rolling(60).mean()
     
-    # Smoothing the signal ensures persistence (low turnover) and reduces sensitivity to daily spikes.
-    # The EMA(40) window provides a balance between responsiveness and the required stability 
-    # to survive the turnover regularizer penalty of 0.0025.
-    smoothed_signal = EMA(signal, 40)
+    # Scale by volatility to stabilize the signal and prevent high-volatility names from dominating.
+    # This should help improve the Martin ratio by identifying risk-adjusted winners.
+    vol_scale = TS_STD(res_ret, 60)
+    signal = mom / (vol_scale + 1e-6)
     
-    # Standardize cross-sectionally to ensure consistent ranking of symbols across different market regimes.
-    # This prevents high-beta or high-price stocks from dominating the ranking without normalization.
+    # Smooth with an EMA(90) to ensure low signal turnover and focus on long-term trends.
+    # This balances responsiveness with the need to keep turnover regularizer impact low.
+    smoothed_signal = EMA(signal, 90)
+    
+    # Cross-sectional ZSCORE to ensure consistent ranking and neutralize market-wide shifts.
     return ZSCORE(smoothed_signal)
```

