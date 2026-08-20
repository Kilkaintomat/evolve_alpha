# Фактор `93006e8d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and macro indicators
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()

    # Calculate Microstructure Divergence: VWAP vs Close pressure
    # Normalizing by Parkinson range (H/L) makes the signal volatility-invariant
    parkinson = (h / l).rolling(20).mean()
    raw_signal = ((vw / c) - 1.0) / (parkinson + 1e-6)

    # Macro-Conditioning: FX trend interaction
    # USDRUB 60-bar mean trend signals shifts in systemic liquidity
    fx_trend = usdrub.rolling(60).mean().pct_change(20).reindex(c.index, axis=0)
    macro_signal = raw_signal.mul(fx_trend, axis=0)

    # Market Neutralization: Residualize against market beta
    # Lagged beta ensures no forward-looking bias during execution
    beta = REGBETA(ret, mkt, 250)
    residual = macro_signal - (beta.shift(1) * mkt)

    # Temporal Smoothing: DECAYLINEAR reduces signal churn
    # Enforces lower turnover compared to EMA, preserving capital against execution costs
    final_signal = DECAYLINEAR(residual, 60)

    return final_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2580 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6223 | она же до штрафа за оборот |
| `rank_ic` | +0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3731 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0584 | RankICIR на окне допуска |
| `sharpe_val` | +0.3202 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1222 | Calmar там же |
| `mdd_val` | +0.4018 | максимальная просадка там же |
| `b2_sharpe` | -1.0344 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2423 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0021 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +352.1134 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9573 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7246 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3439c8da`; explore=`f0a0d89a`; inspirations=`88afc093`, `63cc1482`

## Why this mutation
The mutation combines the high-conviction microstructure signal from Parent 1 with a robust macro-conditioning mechanism derived from Inspiration 1, focusing on reducing signal turnover and style correlation. By replacing the noisy RSI ratio with a volatility-scaled VWAP divergence and applying USDRUB-trend macro modulation, the factor shifts from a fragile momentum clone to a structural, regime-aware liquidity anomaly.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.
- Integrate volume-price interplay by using volume-weighted returns or VWAP-deviation instead of raw close-price returns to reduce noise and improve execution stability.

## Concrete changes from the parent
1. **Introduced volatility scaling using the Parkinson Range (High/Low) to normalize the microstructure signal.** — Normalizing the signal by realized intraday volatility helps dampen noise during high-volatility regimes, leading to a more consistent and cross-sectionally stable factor ranking.
2. **Replaced simple EMA smoothing with a 60-bar DECAYLINEAR filter and incorporated a 60-bar rolling USDRUB FX trend as a structural multiplier.** — DECAYLINEAR provides a more persistent signal by assigning higher weight to recent information while preserving historical context; FX trend conditioning adds a macro-structural alpha layer that differentiates the factor from simple style clones.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `93006e8d` | 3 | evolved | -0.2580 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3439c8da.py
+++ child/93006e8d.py
@@ -1,22 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, REGBETA
+from helper import DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price fields and market data
+    # Extract prices and macro indicators
     c = panel['close'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    # Calculate VWAP-to-Close ratio as a microstructure proxy for liquidity pressure
-    # Divergence indicates potential institutional accumulation or distribution
-    raw_signal = (vw / c) - 1.0
-    # Estimate rolling beta to neutralize market sensitivity (250-bar window)
+    usdrub = panel['usdrub'].groupby(level='begin').first()
+
+    # Calculate Microstructure Divergence: VWAP vs Close pressure
+    # Normalizing by Parkinson range (H/L) makes the signal volatility-invariant
+    parkinson = (h / l).rolling(20).mean()
+    raw_signal = ((vw / c) - 1.0) / (parkinson + 1e-6)
+
+    # Macro-Conditioning: FX trend interaction
+    # USDRUB 60-bar mean trend signals shifts in systemic liquidity
+    fx_trend = usdrub.rolling(60).mean().pct_change(20).reindex(c.index, axis=0)
+    macro_signal = raw_signal.mul(fx_trend, axis=0)
+
+    # Market Neutralization: Residualize against market beta
+    # Lagged beta ensures no forward-looking bias during execution
     beta = REGBETA(ret, mkt, 250)
-    # Residualize the signal: remove the exposure to the market factor (beta * market return)
-    # This helps isolate stock-specific microstructure dynamics
-    residual_signal = raw_signal - (beta.shift(1) * mkt)
-    # Apply EMA smoothing to reduce daily churn and improve signal persistence
-    # Window of 20 bars balances responsiveness with turnover reduction
-    smoothed_signal = EMA(residual_signal, 20)
-    return smoothed_signal+    residual = macro_signal - (beta.shift(1) * mkt)
+
+    # Temporal Smoothing: DECAYLINEAR reduces signal churn
+    # Enforces lower turnover compared to EMA, preserving capital against execution costs
+    final_signal = DECAYLINEAR(residual, 60)
+
+    return final_signal
```

