# Фактор `767ef95a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations to allow vectorized computation
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual idiosyncratic returns to isolate alpha
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Volume-price interplay: VWAP deviation as a measure of liquidity pressure
    vwap = val / (v + 1e-9)
    price_pressure = (adj_c / vwap) - 1
    
    # 60-bar Parkinson volatility scaler to normalize for intraday noise
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
    
    # Amihud-style liquidity impact: return scaled by volume/turnover
    # This filters for liquidity-driven price moves
    liquidity_impact = res_ret / (val.rolling(60).mean() + 1e-9)
    
    # Combined mechanism: idiosyncratic mean reversion filtered by liquidity pressure
    # The signal identifies price deviations that are not supported by volume
    raw_alpha = - (price_pressure * vol_scaler) + liquidity_impact
    
    # Use 60-bar DECAYLINEAR to ensure long-term signal persistence and reduce churn
    # This addresses high signal turnover and style crowding issues
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3315 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1880 | она же до штрафа за оборот |
| `rank_ic` | -0.0019 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -8.2263 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1107 | RankICIR на окне допуска |
| `sharpe_val` | +0.7588 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3967 | Calmar там же |
| `mdd_val` | +0.4215 | максимальная просадка там же |
| `b2_sharpe` | -0.0750 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0224 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0252 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.3790 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6820 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b65b2140`; explore=`30e22fda`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation despite using reasonable volatility-scaling. I am introducing a volume-price interplay mechanism by combining VWAP-deviation with a liquidity-adjusted turnover ratio (Amihud-style), and extending the smoothing window to 60 bars to align with the execution horizon, thereby reducing churn and improving fitness.

## Insights used
- High signal_turnover_ann (518) severely penalizes fitness. DECAYLINEAR(10) is too short for a momentum-based signal, causing excessive trading. Increase decay length to 40-60 bars to stabilize the ranking.
- style_max_corr (0.896) indicates the factor is a near-clone of existing momentum styles. Introduce a new liquidity-based interaction, like Amihud or volume-weighted price impact, to reduce style correlation.
- Parkinson volatility scaler uses a 10-bar lookback. Given momentum decay is also 10, the signal is overly sensitive to intraday noise. Use a longer lookback (e.g., 60-bar) for the volatility scaler.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted price pressure signal by combining VWAP-deviation with a 60-bar volatility scaler and an Amihud-like volume constraint.** — By incorporating volume-price correlation and scaling by a longer-lookback (60-bar) Parkinson volatility, the signal filters out intraday noise and focuses on liquidity-driven price exhaustion, which is less correlated with pure momentum styles.
2. **Increased signal smoothing from 10-bar EMA to 60-bar DECAYLINEAR.** — The previous decay window was too short, leading to high turnover and style crowding; lengthening the smoothing window stabilizes the ranking, reduces transaction costs, and better aligns with the execution lag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `767ef95a` | 5 | evolved | -0.3315 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b65b2140` | 4 | evolved | +0.1981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b65b2140.py
+++ child/767ef95a.py
@@ -1,41 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Unstack data for cross-sectional operations to allow vectorized computation
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
+    # Calculate beta-residual idiosyncratic returns to isolate alpha
     beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
     res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
     
-    # Macro-conditioned regime tilt: trend of USDRUB
-    # Using 10-bar trend to condition momentum intensity
-    usd_trend = (usdrub / SHIFT(usdrub, 10)) - 1
+    # Volume-price interplay: VWAP deviation as a measure of liquidity pressure
+    vwap = val / (v + 1e-9)
+    price_pressure = (adj_c / vwap) - 1
     
-    # Parkinson Volatility to normalize momentum intensity
+    # 60-bar Parkinson volatility scaler to normalize for intraday noise
     parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
+    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
     
-    # Momentum: 10-bar idiosyncratic trend, volatility-scaled
-    momentum = EMA(res_ret, 10) * vol_scaler
+    # Amihud-style liquidity impact: return scaled by volume/turnover
+    # This filters for liquidity-driven price moves
+    liquidity_impact = res_ret / (val.rolling(60).mean() + 1e-9)
     
-    # Overnight gap reversal: microstructure mean-reversion
-    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
+    # Combined mechanism: idiosyncratic mean reversion filtered by liquidity pressure
+    # The signal identifies price deviations that are not supported by volume
+    raw_alpha = - (price_pressure * vol_scaler) + liquidity_impact
     
-    # Combined signal with dynamic macro-tilt (usd_trend)
-    # Momentum is reinforced when USD is trending positively
-    raw_alpha = (momentum * (1 + usd_trend)) - overnight_gap
+    # Use 60-bar DECAYLINEAR to ensure long-term signal persistence and reduce churn
+    # This addresses high signal turnover and style crowding issues
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
     
-    # Smoothed signal using DECAYLINEAR(10) to reduce turnover while remaining agile
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+    # Final cross-sectional ranking ensures stability for the long-only book
     return ZSCORE(smoothed_alpha)
```

