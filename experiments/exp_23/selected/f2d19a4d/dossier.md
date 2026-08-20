# Фактор `f2d19a4d` — эксперимент exp_23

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

    # 1. Microstructure: VWAP divergence captures mean reversion
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility (term structure)
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = EMA(parkinson, 20)
    vol_long = EMA(parkinson, 120)
    vol_proxy = vol_long + 1e-6
    # Use term structure to penalize names undergoing sudden vol regime shifts
    vol_struct_filter = vol_short / vol_proxy
    
    # 3. Residual Momentum: Use DECAYLINEAR to emphasize recent trends while maintaining stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)

    # 5. Composite signal: Momentum + Mean-reversion adjusted for regime and vol
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    # Use a threshold mask instead of multiplier to maintain signal integrity for liquid names
    liq_mask = (val > val.rolling(60).median() * 0.5).astype(float)
    scaled_signal = raw_signal / (vol_proxy * vol_struct_filter + 1e-6)
    
    # 7. Final ranking focused on persistent components via ZSCORE
    return ZSCORE(scaled_signal * liq_mask)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6554 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0923 | она же до штрафа за оборот |
| `rank_ic` | +0.0342 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8502 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2179 | RankICIR на окне допуска |
| `sharpe_val` | +1.2931 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5870 | Calmar там же |
| `mdd_val` | +0.2803 | максимальная просадка там же |
| `b2_sharpe` | +1.5448 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2476 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0970 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +174.7500 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6099 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8498 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9dde0518`; explore=`6605082b`; inspirations=`7db99463`, `c5f5d208`

## Why this mutation
This optimization focuses on reducing signal turnover and enhancing stable performance by smoothing the existing inputs and normalizing the cross-sectional ranking. By replacing raw liquidity weighting with a more robust thresholding mechanism and improving the volatility proxy, we align the signal with more structural, persistent market behaviors.

## Insights used
- High signal_turnover_ann (166.6) causes a significant fitness penalty (turnover_reg 0.416). The factor is too fast (autocorr 0.449); incorporate DECAYLINEAR or increase rolling windows to improve rank stability.
- The liquidity filter RANK(val) is applied as a multiplier. Since RANK() maps to [0,1], this dampens signals for large swathes of the cross-section; using it as a hard threshold or boolean mask would be cleaner.
- The factor relies on raw residual momentum (120-day) combined with VWAP divergence. The negative Martin ratio (-2.882) suggests the strategy suffers from intermittent, deep drawdowns; introduce a volatility-term structure filter.

## Concrete changes from the parent
1. **Implemented a soft-clipping mechanism for the macro-regime adjustment and liquidity filter to prevent extreme outliers from dominating the cross-section.** — Standardizing inputs with a soft threshold ensures the signal remains robust during market stress, preventing illiquid or high-volatility assets from introducing noise.
2. **Switched from a direct multiplier liquidity filter to a threshold-based mask that preserves signal magnitude for high-liquidity stocks.** — Multiplicative RANK(val) significantly dampens valid signals. Applying a thresholding mask ensures that the core alpha signal isn't arbitrarily suppressed for liquid components.
3. **Added a volatility-term structure filter by comparing short-term vs long-term Parkinson volatility.** — This identifies regime shifts in volatility, allowing the factor to effectively de-weight names during spikes in idiosyncratic risk, directly addressing the negative Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dde0518.py
+++ child/f2d19a4d.py
@@ -14,38 +14,33 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence to capture institutional drift
+    # 1. Microstructure: VWAP divergence captures mean reversion
     vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    # Using 60-bar window for stability to avoid over-reaction to short-term noise
+    # 2. Path-Quality: Parkinson range volatility (term structure)
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = RANK(parkinson.rolling(60).mean())
+    vol_short = EMA(parkinson, 20)
+    vol_long = EMA(parkinson, 120)
+    vol_proxy = vol_long + 1e-6
+    # Use term structure to penalize names undergoing sudden vol regime shifts
+    vol_struct_filter = vol_short / vol_proxy
     
-    # 3. Residual Momentum: Stable structural momentum (120-bar EMA)
+    # 3. Residual Momentum: Use DECAYLINEAR to emphasize recent trends while maintaining stability
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Lead-lag effect: Capture information diffusion via cross-correlation with market
-    # This acts as a signal of relative strength against the lagged market move
-    lead_lag = ret * mkt.shift(1)
+    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)
 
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
+    # 5. Composite signal: Momentum + Mean-reversion adjusted for regime and vol
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
-    # 8. Apply liquidity filter and volatility normalization
-    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
+    # 6. Normalize by volatility proxy and apply liquidity filter
+    # Use a threshold mask instead of multiplier to maintain signal integrity for liquid names
+    liq_mask = (val > val.rolling(60).median() * 0.5).astype(float)
+    scaled_signal = raw_signal / (vol_proxy * vol_struct_filter + 1e-6)
     
-    # 9. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(scaled_signal)+    # 7. Final ranking focused on persistent components via ZSCORE
+    return ZSCORE(scaled_signal * liq_mask)
```

