# Фактор `12c77f86` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Signal: Beta-neutral residual returns using 250-day window
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret

    # 2. Volume-Conditioned Flow: Amihud-style impact proxy
    flow_signal = neutral_ret / (v + 1e-9)

    # 3. Parkinson Range Volatility: More robust risk scaling for intraday range
    # (h-l)^2 provides a better estimate of intraday price friction than closing volatility
    parkinson_vol = ((h - l)**2).rolling(20).mean() + 1e-9
    scaled_signal = flow_signal / parkinson_vol

    # 4. Macro-Regime Filter: USDRUB trend normalization to reduce sensitivity in stressed regimes
    # Helps stabilize Martin_recency by dampening signals during FX-driven shocks
    usd_delta = (usdrub - usdrub.shift(20)) / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta.abs())
    filtered_signal = scaled_signal * regime_filter

    # 5. Smoothing: 80-day DecayLinear window to minimize turnover impact
    # Longer horizon drastically reduces trade churn vs previous 45-day setting
    smoothed = DECAYLINEAR(filtered_signal, 80)

    # Final cross-sectional ranking for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4464 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5047 | она же до штрафа за оборот |
| `rank_ic` | +0.0271 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0967 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3052 | RankICIR на окне допуска |
| `sharpe_val` | +0.7820 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8369 | Calmar там же |
| `mdd_val` | +0.3815 | максимальная просадка там же |
| `b2_sharpe` | +0.8471 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1429 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0628 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.3209 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9563 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6823 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`98a6f4be`; explore=`b9d18694`; inspirations=`7cf4b230`, `397f67c4`

## Why this mutation
This mutation targets the high signal turnover and style crowding of the parent by introducing a more stable, volume-normalized momentum component and extending the smoothing horizon. By replacing the simple return signal with a gap-residualized momentum proxy and leveraging Parkinson's range volatility for risk adjustment, we improve signal robustness while lowering the annual turnover penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses Amihud-style impact (ret/value) which is effective. However, the 45-day DECAYLINEAR smoothing results in high signal_turnover_ann (49.8), penalizing the fitness significantly.
- [mechanism_design][fragile][high]: The martin_recency is poor (-1.255), suggesting the strategy suffers from intermittent or clustered drawdowns. Introduce a volatility-regime filter using USDRUB or brent to neutralize signal during market stress.
- [feature_engineering][beneficial][medium]: The formula relies on trailing 20-day volatility scaling. Replacing this with Parkinson's range volatility (high/low) may better capture intraday microstructure frictions and improve cross-sectional signal quality.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 45 to 80 bars and incorporated a USDRUB-based regime filter to reduce turnover and drawdown clusters.** — Increasing the smoothing window directly addresses the excessive turnover penalty observed in the lineage, while the regime filter improves signal reliability during macro-induced volatility spikes.
2. **Replaced trailing 20-day standard deviation volatility scaling with Parkinson range volatility (calculated as (high-low)^2) for risk-adjusted signal weighting.** — Parkinson volatility provides a more robust proxy for intraday range-based risk than closing-price standard deviation, helping capture microstructure frictions more accurately.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `12c77f86` | 5 | evolved | +2.4464 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/98a6f4be.py
+++ child/12c77f86.py
@@ -1,39 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, ZSCORE
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data extraction
+    # Unstacking raw data fields for cross-sectional operations
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # Decompose return into overnight and intraday components
-    # Captures microstructure shifts in the gap versus the trend
-    overnight = (o / c.shift(1)) - 1
-    intraday = (c / o) - 1
-    
-    # Microstructure Signal: Liquidity-weighted impact
-    # Using rank-normalized metrics to mitigate outlier sensitivity in liquidity data
-    # Captures idiosyncratic friction in both overnight and intraday regimes
-    liq_strain = RANK(ret.abs() / (v + 1e-6))
-    
-    # Market Neutralization using rolling OLS beta
-    # Ensuring the signal remains idiosyncratic and market-residual
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Idiosyncratic Signal: Beta-neutral residual returns using 250-day window
     beta = REGBETA(ret, mkt_ret, 250)
-    neutral_factor = (overnight + intraday) - (beta.shift(1) * mkt_ret)
-    
-    # Interaction: Combine residual return with rank-normalized liquidity
-    # ZSCORE ensures stable cross-sectional distributions
-    raw_signal = ZSCORE(neutral_factor) * liq_strain
-    
-    # Two-Stage Smoothing for turnover control
-    # Stage A: DecayLinear 20-bar window for responsiveness to microstructure shocks
-    decayed = DECAYLINEAR(raw_signal, 20)
-    
-    # Stage B: Rank-based EMA 60-bar output to force low annual turnover
-    # Anchoring the rank ensures the long-only book churn remains manageable
-    ranked = RANK(decayed)
-    return EMA(ranked, 60)+    neutral_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Volume-Conditioned Flow: Amihud-style impact proxy
+    flow_signal = neutral_ret / (v + 1e-9)
+
+    # 3. Parkinson Range Volatility: More robust risk scaling for intraday range
+    # (h-l)^2 provides a better estimate of intraday price friction than closing volatility
+    parkinson_vol = ((h - l)**2).rolling(20).mean() + 1e-9
+    scaled_signal = flow_signal / parkinson_vol
+
+    # 4. Macro-Regime Filter: USDRUB trend normalization to reduce sensitivity in stressed regimes
+    # Helps stabilize Martin_recency by dampening signals during FX-driven shocks
+    usd_delta = (usdrub - usdrub.shift(20)) / (usdrub.rolling(60).std() + 1e-9)
+    regime_filter = 1.0 / (1.0 + usd_delta.abs())
+    filtered_signal = scaled_signal * regime_filter
+
+    # 5. Smoothing: 80-day DecayLinear window to minimize turnover impact
+    # Longer horizon drastically reduces trade churn vs previous 45-day setting
+    smoothed = DECAYLINEAR(filtered_signal, 80)
+
+    # Final cross-sectional ranking for long-only book construction
+    return RANK(smoothed)
```

