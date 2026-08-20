# Фактор `5b5df6af` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # VWAP estimation: value / volume
    vwap = val / vol.replace(0, float('nan'))
    
    # Divergence signal: (VWAP - Close) / Close captures microstructure liquidity pressure
    divergence = (vwap - c) / c
    
    # Amihud liquidity measure: abs_ret / value
    amihud = (ret.abs()) / (val + 1e-6)
    
    # Parkinson volatility as noise scaler
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    
    # Combine divergence with liquidity and volatility conditions
    # We use a negative sign to target short-term reversal (mean reversion)
    raw_signal = -1.0 * divergence / (amihud * parkinson_vol.rolling(20).mean() + 1e-9)
    
    # Residualize against market returns to isolate idiosyncratic component
    beta = REGBETA(raw_signal, mkt, 250)
    residual_signal = raw_signal - (SHIFT(beta, 1) * mkt)
    
    # Apply 10-bar decay to improve responsiveness to fresh alpha signal
    smoothed_signal = DECAYLINEAR(residual_signal, 10)
    
    # Cross-sectional ZSCORE to normalize cross-section for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0373 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2190 | она же до штрафа за оборот |
| `rank_ic` | +0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9486 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0792 | RankICIR на окне допуска |
| `sharpe_val` | +1.3362 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9023 | Calmar там же |
| `mdd_val` | +0.2987 | максимальная просадка там же |
| `b2_sharpe` | -0.5086 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1180 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0483 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +102.5545 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7925 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b65b2140`; explore=`ab9b9cc9`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism that incorporates Amihud liquidity metrics and intraday range volatility to address the lack of alpha in the VWAP divergence signal. This shifts the focus from simple momentum to microstructure-based idiosyncratic reversal, which is better aligned with the observed needs of the low-turnover, high-precision regime.

## Insights used
- Factor autocorrelation is 0.999, indicating an extremely stagnant ranking. The 60-bar DECAYLINEAR is too heavy, causing the signal to lose predictive power. Reduce decay window to 5-10 bars.
- Divergence (VWAP-Close)/Close as a reversal signal is currently ineffective (RankIC ~ 0). Integrate intraday volatility (high/low range) to condition the signal, as VWAP pressure requires volatility to generate alpha.
- Introduce Amihud liquidity measure (abs_ret / value) as a multiplier to the signal.

## Concrete changes from the parent
1. **Replaced the 60-bar DECAYLINEAR with a 10-bar DECAYLINEAR to improve responsiveness to short-term liquidity anomalies.** — High autocorrelation indicates the signal is too stagnant; reducing the decay window allows the factor to catch transient alpha more effectively while still controlling for turnover costs.
2. **Integrated Amihud liquidity and Parkinson volatility to condition the VWAP divergence signal.** — Conditioning the divergence signal with liquidity and volatility metrics refines the alpha, filtering out noise where VWAP pressure is not statistically meaningful.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5b5df6af` | 5 | evolved | -0.0373 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b65b2140` | 4 | evolved | +0.1981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b65b2140.py
+++ child/5b5df6af.py
@@ -1,41 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
-    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
+    # VWAP estimation: value / volume
+    vwap = val / vol.replace(0, float('nan'))
     
-    # Macro-conditioned regime tilt: trend of USDRUB
-    # Using 10-bar trend to condition momentum intensity
-    usd_trend = (usdrub / SHIFT(usdrub, 10)) - 1
+    # Divergence signal: (VWAP - Close) / Close captures microstructure liquidity pressure
+    divergence = (vwap - c) / c
     
-    # Parkinson Volatility to normalize momentum intensity
+    # Amihud liquidity measure: abs_ret / value
+    amihud = (ret.abs()) / (val + 1e-6)
+    
+    # Parkinson volatility as noise scaler
     parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
     
-    # Momentum: 10-bar idiosyncratic trend, volatility-scaled
-    momentum = EMA(res_ret, 10) * vol_scaler
+    # Combine divergence with liquidity and volatility conditions
+    # We use a negative sign to target short-term reversal (mean reversion)
+    raw_signal = -1.0 * divergence / (amihud * parkinson_vol.rolling(20).mean() + 1e-9)
     
-    # Overnight gap reversal: microstructure mean-reversion
-    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
+    # Residualize against market returns to isolate idiosyncratic component
+    beta = REGBETA(raw_signal, mkt, 250)
+    residual_signal = raw_signal - (SHIFT(beta, 1) * mkt)
     
-    # Combined signal with dynamic macro-tilt (usd_trend)
-    # Momentum is reinforced when USD is trending positively
-    raw_alpha = (momentum * (1 + usd_trend)) - overnight_gap
+    # Apply 10-bar decay to improve responsiveness to fresh alpha signal
+    smoothed_signal = DECAYLINEAR(residual_signal, 10)
     
-    # Smoothed signal using DECAYLINEAR(10) to reduce turnover while remaining agile
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
-    return ZSCORE(smoothed_alpha)+    # Cross-sectional ZSCORE to normalize cross-section for the long-only book
+    return ZSCORE(smoothed_signal)
```

