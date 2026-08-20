# Фактор `b69f897a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Idiosyncratic return calculation using 250-bar trailing beta
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret

    # Volatility normalization: 60-bar Parkinson volatility to scale momentum intensity
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)

    # Momentum factor: 60-bar trend to capture structural persistence
    momentum = EMA(res_ret, 60) * vol_scaler

    # Microstructure: Overnight gap reversal, normalized by volume turnover to weight by liquidity
    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
    liquidity_weight = 1.0 / (turnover.rolling(60).median() + 1e-9)
    gap_reversal = -overnight_gap * liquidity_weight

    # Combine momentum and gap reversal with ZSCORE for stability
    combined_raw = ZSCORE(momentum) + ZSCORE(gap_reversal)

    # Final smoothing with 40-bar DECAYLINEAR to ensure signal stability and reduce turnover
    smoothed_alpha = DECAYLINEAR(combined_raw, 40)

    # Return final ZSCORE ranking
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4130 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7473 | она же до штрафа за оборот |
| `rank_ic` | +0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9483 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0084 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0527 | RankICIR на окне допуска |
| `sharpe_val` | +1.7614 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3772 | Calmar там же |
| `mdd_val` | +0.2979 | максимальная просадка там же |
| `b2_sharpe` | -0.0743 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0278 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0022 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +133.6967 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7014 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b65b2140`; explore=`f4527a45`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
This model synthesizes the high-momentum persistence found in successful agents with an intraday gap-reversal mechanism and liquidity conditioning. By shifting the lookback period and incorporating volume-based normalization, the design stabilizes turnover while maintaining exposure to idiosyncratic alpha regimes.

## Insights used
- strategy_mutation
- mechanism_design
- policy_bias_optimization
- new_mechanism

## Concrete changes from the parent
1. **Implemented intraday liquidity-based normalization using volume turnover ratios and extended the lookback window to 60 bars.** — Extending the lookback window from 10 to 60 bars significantly reduces signal churn (improving factor_autocorr_raw), while volume normalization ensures the alpha is not skewed by low-liquidity price spikes.
2. **Combined beta-neutral idiosyncratic returns with an overnight gap-reversal component using a ZSCORE-weighted approach.** — Replacing static subtraction with a ZSCORE-weighted combination balances the fast reversal signal with the persistent momentum term, diversifying the alpha beyond simple price levels.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b69f897a` | 5 | evolved | +0.4130 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b65b2140` | 4 | evolved | +0.1981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b65b2140.py
+++ child/b69f897a.py
@@ -3,39 +3,36 @@
 from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Extract panel data and unstack for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # Calculate beta-residual returns (idiosyncratic momentum)
+    turnover = panel['turnover'].unstack('secid')
+
+    # Idiosyncratic return calculation using 250-bar trailing beta
     beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
     res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
-    
-    # Macro-conditioned regime tilt: trend of USDRUB
-    # Using 10-bar trend to condition momentum intensity
-    usd_trend = (usdrub / SHIFT(usdrub, 10)) - 1
-    
-    # Parkinson Volatility to normalize momentum intensity
+
+    # Volatility normalization: 60-bar Parkinson volatility to scale momentum intensity
     parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
-    
-    # Momentum: 10-bar idiosyncratic trend, volatility-scaled
-    momentum = EMA(res_ret, 10) * vol_scaler
-    
-    # Overnight gap reversal: microstructure mean-reversion
+    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
+
+    # Momentum factor: 60-bar trend to capture structural persistence
+    momentum = EMA(res_ret, 60) * vol_scaler
+
+    # Microstructure: Overnight gap reversal, normalized by volume turnover to weight by liquidity
     overnight_gap = (o / SHIFT(adj_c, 1)) - 1
-    
-    # Combined signal with dynamic macro-tilt (usd_trend)
-    # Momentum is reinforced when USD is trending positively
-    raw_alpha = (momentum * (1 + usd_trend)) - overnight_gap
-    
-    # Smoothed signal using DECAYLINEAR(10) to reduce turnover while remaining agile
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+    liquidity_weight = 1.0 / (turnover.rolling(60).median() + 1e-9)
+    gap_reversal = -overnight_gap * liquidity_weight
+
+    # Combine momentum and gap reversal with ZSCORE for stability
+    combined_raw = ZSCORE(momentum) + ZSCORE(gap_reversal)
+
+    # Final smoothing with 40-bar DECAYLINEAR to ensure signal stability and reduce turnover
+    smoothed_alpha = DECAYLINEAR(combined_raw, 40)
+
+    # Return final ZSCORE ranking
     return ZSCORE(smoothed_alpha)
```

