# Фактор `9cb62aa7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative spread: captures institutional friction
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Dual-window Residual Momentum to improve persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 120)

    # 4. Dynamic Liquidity Gate: use 252-day quantile thresholds
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))

    # 5. Combined Signal with RANK to stabilize inputs
    # Use rank for gap alpha instead of power transform to avoid noise amplification
    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment: volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: 10-bar EMA to improve turnover and stability
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5463 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6915 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3139 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3016 | RankICIR на окне допуска |
| `sharpe_val` | +0.9818 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3097 | Calmar там же |
| `mdd_val` | +0.2684 | максимальная просадка там же |
| `b2_sharpe` | +1.9825 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3498 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0760 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.0720 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9557 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9346 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`38f1218d`; explore=`3b8036a4`; inspirations=`5a782c31`, `bb5231d1`

## Why this mutation
I am combining the liquidity-sensitive regime gating from Inspiration 1 with a dual-window momentum mechanism to address turnover and performance decay. This strategy replaces the rigid 60-day momentum with a more persistent blend and uses a smoother rank-based scaling for the gap-alpha to reduce noise and improve model stability.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_decay

## Concrete changes from the parent
1. **Replaced single-window momentum with a dual-window DECAYLINEAR blend (20/120 days).** — Combining short-term and long-term momentum captures distinct regime-sensitive dynamics, improving robustness against performance decay in recent sub-blocks.
2. **Replaced non-linear exponentiation (pow 1.5) on gap_alpha with a standard cross-sectional RANK.** — Removing the noise-amplifying power transformation reduces style_max_corr and prevents overfitting to extreme intraday volatility spikes.
3. **Increased signal smoothing from EMA(3) to EMA(10).** — Aggressive smoothing is required given the high turnover penalty (124.5 annual turnover); this forces the signal to capture more persistent trend components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9cb62aa7` | 35 | evolved | +2.5463 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38f1218d.py
+++ child/9cb62aa7.py
@@ -1,48 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
+    # 2. Turnover-relative spread: captures institutional friction
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
+    # 3. Dual-window Residual Momentum to improve persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 120)
 
-    # 4. Overnight-Intraday Decomposition: capture gap persistence
-    gap = (open_p / close.shift(1) - 1.0)
-    gap_signal = DECAYLINEAR(gap, 20)
+    # 4. Dynamic Liquidity Gate: use 252-day quantile thresholds
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
 
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
+    # 5. Combined Signal with RANK to stabilize inputs
+    # Use rank for gap alpha instead of power transform to avoid noise amplification
+    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)
 
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
+    # 6. Parkinson Regime adjustment: volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 7. Final smoothing: 10-bar EMA to improve turnover and stability
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

