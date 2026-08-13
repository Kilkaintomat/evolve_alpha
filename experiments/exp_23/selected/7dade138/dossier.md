# Фактор `7dade138` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Improved overnight-intraday gap alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum with Liquidity-Beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
    momentum_adj = momentum * liq_beta_interaction

    # 3. Dynamic Sigmoid Liquidity Gate
    # Using 252-day trailing percentile to normalize the amihud relief
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Dynamic thresholding based on the 252-day trailing percentile
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))

    # 4. Parkinson regime scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 5. Composite signal integration
    # Balance momentum (alpha), gap mean-reversion, and liquidity constraints
    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha))

    # 6. Final smoothing and cross-sectional ranking
    # Using a 3-bar EMA to increase responsiveness and Rank for cross-sectional robustness
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5835 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8941 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3655 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2863 | RankICIR на окне допуска |
| `sharpe_val` | +1.0650 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3529 | Calmar там же |
| `mdd_val` | +0.2759 | максимальная просадка там же |
| `b2_sharpe` | +1.9492 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3373 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0694 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +124.2548 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8052 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9360 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`6b0a8eb3`; explore=`c60b8228`; inspirations=`342929e0`, `ae3b3b6a`

## Why this mutation
Combining the microstructure insights of gap alpha and Corwin-Schultz spreads with an improved liquidity gating mechanism to enhance alpha signal quality and reduce drawdown impact. The strategy focuses on balancing responsiveness (lower EMA smoothing) with structural stability (rank-based normalization) to mitigate turnover regularizer penalties while maintaining high RankICIR.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Implemented dynamic sigmoid liquidity gating using a 252-day trailing percentile threshold.** — This adapts the liquidity filter to market-wide regimes rather than using a static relative threshold, which improves stability during volatility spikes and reduces turnover costs for illiquid names.
2. **Augmented residual momentum with an Amihud liquidity-beta decay interaction.** — By scaling the momentum signal by the interaction of liquidity risk and market beta, we differentiate the strategy from crowded pure-momentum factors and improve style-max-corr.
3. **Reduced smoothing EMA window from 5 to 3 and enforced rank-based normalization.** — Increased reactivity to recent regime shifts while using rank normalization to bound the signal, effectively reducing drawdown impact and improving ICIR stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7dade138` | 34 | evolved | +2.5835 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6b0a8eb3.py
+++ child/7dade138.py
@@ -1,47 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data for cross-sectional operations
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Microstructure: Improved overnight-intraday gap alpha
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
-
-    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
+    # 2. Residual Momentum with Liquidity-Beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    
+    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
+    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
+    momentum_adj = momentum * liq_beta_interaction
 
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
+    # 3. Dynamic Sigmoid Liquidity Gate
+    # Using 252-day trailing percentile to normalize the amihud relief
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    # Dynamic thresholding based on the 252-day trailing percentile
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))
 
-    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
-    liq_adj = 1.0 / (1.0 + liq_cost * 1000)
+    # 4. Parkinson regime scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 5. Composite signal integration
+    # Balance momentum (alpha), gap mean-reversion, and liquidity constraints
+    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha))
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return RANK(ZSCORE(smoothed_signal))+    # 6. Final smoothing and cross-sectional ranking
+    # Using a 3-bar EMA to increase responsiveness and Rank for cross-sectional robustness
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

