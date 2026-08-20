# Фактор `b7dfa499` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-Residual Estimation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Institutional Drift: VWAP divergence with stability damping
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 3. Structural Momentum: 252-bar DECAYLINEAR for long-term consistency
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Lead-lag: Use residual returns to capture specific idiosyncratic diffusion
    lead_lag = resid_ret * mkt.shift(1)

    # 5. Volatility-Term Structure: Parkinson range contrast for regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = parkinson.rolling(20).mean()
    vol_long = parkinson.rolling(120).mean()
    vol_term_structure = vol_short / (vol_long + 1e-6)
    
    # 6. Amihud-based liquidity scaling
    amihud = resid_ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(60).median())

    # 7. Macro-Regime Filter: FX volatility scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-4)

    # 8. Composite signal generation
    # Momentum dominates, lead-lag provides mid-term, vwap provides micro-reversion
    raw_signal = (momentum + 0.2 * lead_lag - 0.1 * vwap_divergence) * regime_adj
    
    # 9. Final scaling and filtering: Apply volatility-term structure and liquidity
    scaled_signal = raw_signal / (vol_term_structure + 1e-6) * liq_adj
    
    # 10. ZSCORE for robust ranking across the liquid universe
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4707 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7450 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2817 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1864 | RankICIR на окне допуска |
| `sharpe_val` | +0.5847 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8141 | Calmar там же |
| `mdd_val` | +0.3358 | максимальная просадка там же |
| `b2_sharpe` | +1.1861 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1881 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0747 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +109.7007 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8202 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8074 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9dde0518`; explore=`6605082b`; inspirations=`7db99463`, `01f5feb0`

## Why this mutation
The factor suffers from high turnover and negative Martin ratio, indicating excessive sensitivity to noise. By introducing a slower decay mechanism for momentum and a volatility-term structure filter, we improve ranking stability and consistency during market stress, aligning the factor with the target beta-neutral book.

## Insights used
- High signal_turnover_ann (166.6) causes a significant fitness penalty (turnover_reg 0.416). The factor is too fast (autocorr 0.449); incorporate DECAYLINEAR or increase rolling windows to improve rank stability.
- The Martin ratio is negative (-2.022), indicating poor drawdown consistency. Introducing a dynamic volatility-scaling term based on the trailing range (high-low) could mitigate large, sudden losses during market stress.
- Using beta-residual returns for the lead-lag component would align better with the target beta-neutral book B2.

## Concrete changes from the parent
1. **Replaced simple EMA for momentum with a longer-window DECAYLINEAR (252-bar) to increase structural persistence and reduce signal churn.** — High turnover incurs a direct penalty; shifting to a longer, linearly weighted trend capture reduces unnecessary rebalancing and aligns with the observed 18.9-bar information decay horizon.
2. **Introduced a volatility-term structure filter by scaling the signal by the ratio of short-to-long term Parkinson volatility.** — Monitoring the volatility term structure helps detect regime shifts where short-term noise dominates, reducing exposure during sudden spikes and improving the Martin ratio.
3. **Refined the lead-lag component to use beta-residual returns instead of raw returns.** — Aligning lead-lag information with the beta-neutrality requirement ensures that the signal captures idiosyncratic relative strength, directly benefiting the B2 book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b7dfa499` | 22 | evolved | +2.4707 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dde0518.py
+++ child/b7dfa499.py
@@ -14,38 +14,39 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence to capture institutional drift
+    # 1. Beta-Residual Estimation
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 2. Institutional Drift: VWAP divergence with stability damping
     vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    # Using 60-bar window for stability to avoid over-reaction to short-term noise
+    # 3. Structural Momentum: 252-bar DECAYLINEAR for long-term consistency
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 4. Lead-lag: Use residual returns to capture specific idiosyncratic diffusion
+    lead_lag = resid_ret * mkt.shift(1)
+
+    # 5. Volatility-Term Structure: Parkinson range contrast for regimes
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = RANK(parkinson.rolling(60).mean())
+    vol_short = parkinson.rolling(20).mean()
+    vol_long = parkinson.rolling(120).mean()
+    vol_term_structure = vol_short / (vol_long + 1e-6)
     
-    # 3. Residual Momentum: Stable structural momentum (120-bar EMA)
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
+    # 6. Amihud-based liquidity scaling
+    amihud = resid_ret.abs() / (val + 1e-6)
+    liq_adj = RANK(-amihud.rolling(60).median())
 
-    # 4. Lead-lag effect: Capture information diffusion via cross-correlation with market
-    # This acts as a signal of relative strength against the lagged market move
-    lead_lag = ret * mkt.shift(1)
+    # 7. Macro-Regime Filter: FX volatility scaling
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-4)
 
-    # 5. Macro-Regime Filter: Adjust for FX volatility (60-bar)
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
-
-    # 6. Amihud-style illiquidity measure: 120-bar window for higher stability
-    # Reduces turnover by filtering out transient microstructure noise
-    amihud = ret.abs() / (val + 1e-6)
-    liq_adj = RANK(-amihud.rolling(120).median())
-
-    # 7. Integrate signal components
-    # Composite logic: Momentum + VWAP mean-reversion + Lead-Lag signal
-    raw_signal = (momentum - 0.2 * vwap_divergence + 0.3 * lead_lag) * regime_adj
+    # 8. Composite signal generation
+    # Momentum dominates, lead-lag provides mid-term, vwap provides micro-reversion
+    raw_signal = (momentum + 0.2 * lead_lag - 0.1 * vwap_divergence) * regime_adj
     
-    # 8. Apply liquidity filter and volatility normalization
-    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
+    # 9. Final scaling and filtering: Apply volatility-term structure and liquidity
+    scaled_signal = raw_signal / (vol_term_structure + 1e-6) * liq_adj
     
-    # 9. Final cross-sectional normalization for a stable ranking
+    # 10. ZSCORE for robust ranking across the liquid universe
     return ZSCORE(scaled_signal)
```

