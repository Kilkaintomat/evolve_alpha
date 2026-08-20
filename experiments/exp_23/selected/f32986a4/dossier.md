# Фактор `f32986a4` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimation
    # Uses high/low price ratios over 2 days to estimate bid-ask spreads
    # This captures microstructure friction more effectively than static VWAP
    hl_ratio = np.log(high / low + 1e-6)**2
    spread = TS_MEAN(hl_ratio, 2)
    
    # 2. Volatility-Term Structure Filter
    # Ratio of 20-day to 252-day Parkinson volatility determines regime-specific alpha
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_short = TS_MEAN(park, 20)
    vol_long = TS_MEAN(park, 252)
    vol_term_struct = vol_short / (vol_long + 1e-6)
    
    # 3. Mean Reversion Signal
    # Corwin-Schultz spread identifies assets likely to mean-revert due to friction
    # Inverted to prioritize assets exhibiting high friction (higher reversion probability)
    raw_signal = -1.0 * spread * vol_term_struct
    
    # 4. Boolean Liquidity Mask
    # Only include names with median turnover above a robust threshold
    med_val = val.rolling(60).median()
    liquid_mask = (med_val > 1e6).astype(float)
    
    # 5. Final Alpha Construction
    # Mask illiquid names to prevent trading in insufficient liquidity
    # Apply ZSCORE to normalize cross-section for long-only ranking
    final_signal = ZSCORE(raw_signal) * liquid_mask
    
    return final_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0608 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3355 | она же до штрафа за оборот |
| `rank_ic` | +0.0149 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3879 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2207 | RankICIR на окне допуска |
| `sharpe_val` | +0.3753 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6974 | Calmar там же |
| `mdd_val` | +0.2902 | максимальная просадка там же |
| `b2_sharpe` | -0.0351 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0120 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1186 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +109.8861 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8264 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`6605082b`; inspirations=`7db99463`, `69a9b5e1`

## Why this mutation
I am replacing the high-turnover, noisy linear momentum combination with a Corwin-Schultz microstructure friction metric to capture mean-reversion anomalies more reliably. By integrating a volatility-term structure filter and substituting the dampening liquidity-multiplier with a Boolean mask, I expect to improve signal persistence, lower turnover costs, and mitigate the intermittent drawdown issues observed in the lineage.

## Insights used
- strategy_mutation
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Replaced static VWAP divergence with Corwin-Schultz spread estimation as a proxy for microstructure friction.** — Corwin-Schultz provides a more theoretically robust measure of liquidity-driven mean reversion, which is expected to reduce the noise inherent in simple price-to-VWAP ratios.
2. **Replaced the continuous liquidity multiplier (RANK(val)) with a Boolean liquidity mask.** — Continuous multipliers often dampen valid signals in the mid-range of liquidity; a Boolean mask ensures full signal weight for liquid assets while abstaining on illiquid ones.
3. **Integrated a volatility-term structure filter using a ratio of short-term to long-term Parkinson volatility.** — Comparing short-term volatility to a long-term baseline helps identify regimes where mean reversion is more likely to be persistent, reducing the risk of deep drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f32986a4` | 22 | evolved | +1.0608 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/710e4425.py
+++ child/f32986a4.py
@@ -1,46 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Extract core price/volume data
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
-    # Enforcing persistence to lower turnover
-    beta = REGBETA(ret, mkt, 120)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
-
-    # 2. Lead-Lag Alpha: Beta to lagged market returns
-    # Captures delayed response to market-wide information
-    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
-    lead_lag = lagged_beta * mkt.rolling(5).mean()
-
-    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
-    # Using rank-based volume scaling to focus on institutional activity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
-    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
+    # 1. Microstructure: Corwin-Schultz spread estimation
+    # Uses high/low price ratios over 2 days to estimate bid-ask spreads
+    # This captures microstructure friction more effectively than static VWAP
+    hl_ratio = np.log(high / low + 1e-6)**2
+    spread = TS_MEAN(hl_ratio, 2)
     
-    # 5. Composite Alpha Construction
-    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
-    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
+    # 2. Volatility-Term Structure Filter
+    # Ratio of 20-day to 252-day Parkinson volatility determines regime-specific alpha
+    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
+    vol_short = TS_MEAN(park, 20)
+    vol_long = TS_MEAN(park, 252)
+    vol_term_struct = vol_short / (vol_long + 1e-6)
     
-    # 6. Smooth Liquidity Interaction
-    # Exponential rank-based liquidity filter to prioritize liquid names
-    amihud = abs(ret) / (val + 1e-6)
-    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
-    final_signal = raw_signal * liq_filter
-
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # 3. Mean Reversion Signal
+    # Corwin-Schultz spread identifies assets likely to mean-revert due to friction
+    # Inverted to prioritize assets exhibiting high friction (higher reversion probability)
+    raw_signal = -1.0 * spread * vol_term_struct
+    
+    # 4. Boolean Liquidity Mask
+    # Only include names with median turnover above a robust threshold
+    med_val = val.rolling(60).median()
+    liquid_mask = (med_val > 1e6).astype(float)
+    
+    # 5. Final Alpha Construction
+    # Mask illiquid names to prevent trading in insufficient liquidity
+    # Apply ZSCORE to normalize cross-section for long-only ranking
+    final_signal = ZSCORE(raw_signal) * liquid_mask
+    
+    return final_signal
```

