# Фактор `f34ac6b2` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence
    # Captures mean-reversion potential relative to volume-weighted pricing
    divergence = (c - vw) / (vw + 1e-9)
    
    # 2. Overnight component: Captures gap risk/opportunity
    # Shifted to avoid look-ahead; uses yesterday's close to today's open
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Microstructure Risk: Amihud liquidity proxy
    # Penalizes illiquidity (high return volatility per unit of value traded)
    amihud = (ret.abs()) / (val + 1e-9)
    
    # 4. Signal Integration: Combine pressure, gap, and liquidity friction
    # ZSCORE standardizes components before blending for cross-sectional stability
    combined = ZSCORE(divergence) + ZSCORE(gap) - ZSCORE(amihud)
    
    # 5. Market-neutralization: Focus on stock-specific alpha
    # Use 60-bar window for beta to better track current volatility regimes
    beta_est = REGBETA(combined, mkt, 60)
    residual = combined - (beta_est.shift(1) * mkt)
    
    # 6. Persistence: 20-bar EMA to capture faster alpha signals
    # Reducing window from 126 to 20 avoids masking transient but profitable signals
    smoothed = EMA(residual, 20)
    
    # 7. Final ranking for cross-sectional stability
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.2778 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.0728 | она же до штрафа за оборот |
| `rank_ic` | +0.0110 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1398 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2349 | RankICIR на окне допуска |
| `sharpe_val` | +0.8455 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9890 | Calmar там же |
| `mdd_val` | +0.3435 | максимальная просадка там же |
| `b2_sharpe` | +1.7135 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2801 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0481 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +82.0036 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9174 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c01f37c0`; explore=`584d3ae3`; inspirations=`72be62d8`, `3033a7e3`

## Why this mutation
The signal lacked information horizon (decay=1.0) and suffered from noisy macro-regime gates. I replaced the aggressive 126-bar EMA with a balanced 20-bar EMA to capture faster alpha and integrated an overnight gap component and Amihud-style liquidity risk to improve signal conviction and reduce noise.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extremely low information horizon (ic_decay_horizon_raw=1.0). The 126-bar EMA smoothing is too aggressive, masking short-term alpha alpha signals. Reduce EMA window to 5-10 bars to capture faster alpha.
- [strategy_mutation][beneficial][medium]: The liquidity-gate (t / TS_MEAN(t, 60)) is beneficial for coverage but doesn't capture microstructure risk. Introduce an Amihud liquidity proxy (abs(ret) / value) to better penalize illiquid, high-slippage names.
- [mechanism_expansion][beneficial][high]: Introduce an overnight component: (open/prev_close - 1). The current model only uses intraday/close-vwap stats; combining the overnight gap with intraday pressure often decorrelates the signal from pure momentum.

## Concrete changes from the parent
1. **Reduced smoothing window to 20 bars and integrated overnight component.** — Replacing the 126-bar EMA with a 20-bar EMA captures higher-frequency alpha, while the overnight gap (open/prev_close - 1) adds a decorrelated source of return, widening the signal breadth beyond intraday price pressure.
2. **Replaced simple volume liquidity gating with Amihud illiquidity proxy.** — Using abs(ret)/value as a proxy for Amihud liquidity better reflects the actual friction of trading, allowing the factor to naturally penalize illiquid stocks that generate high noise, improving the rank_icir.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f34ac6b2` | 8 | evolved | -1.2778 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c01f37c0.py
+++ child/f34ac6b2.py
@@ -1,42 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, TS_MEAN, SIGNEDPOWER
+from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack primitives
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
     t = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     
     # 1. Microstructure: Normalized VWAP divergence
-    # Measures the cost of liquidity provision, more robust than raw returns
+    # Captures mean-reversion potential relative to volume-weighted pricing
     divergence = (c - vw) / (vw + 1e-9)
     
-    # 2. Liquidity Gate: Normalize by local turnover to suppress low-conviction noise
-    # This ensures only liquid stocks signal regime-sensitive alpha
-    liquidity_gate = t / (TS_MEAN(t, 60) + 1e-9)
+    # 2. Overnight component: Captures gap risk/opportunity
+    # Shifted to avoid look-ahead; uses yesterday's close to today's open
+    gap = (o / c.shift(1)) - 1.0
     
-    # 3. Macro-Conditioning: Non-linear sensitivity to USDRUB trend
-    # Using SIGNEDPOWER on beta captures non-linear macro-regime shifts
-    macro_trend = TS_MEAN(usdrub.pct_change(1), 60)
-    macro_sens = REGBETA(divergence, usdrub, 60)
-    macro_interaction = SIGNEDPOWER(macro_sens, 1.5)
+    # 3. Microstructure Risk: Amihud liquidity proxy
+    # Penalizes illiquidity (high return volatility per unit of value traded)
+    amihud = (ret.abs()) / (val + 1e-9)
     
-    # 4. Signal construction with non-linear interaction
-    # Interaction of liquidity-gate and macro-conditioned divergence
-    raw_signal = divergence * liquidity_gate * macro_interaction
+    # 4. Signal Integration: Combine pressure, gap, and liquidity friction
+    # ZSCORE standardizes components before blending for cross-sectional stability
+    combined = ZSCORE(divergence) + ZSCORE(gap) - ZSCORE(amihud)
     
-    # 5. Beta-Neutralization: Residualize against market returns
-    # Focus on stock-specific alpha rather than market exposure
-    beta_est = REGBETA(raw_signal, mkt, 250)
-    residual = raw_signal - (beta_est.shift(1) * mkt)
+    # 5. Market-neutralization: Focus on stock-specific alpha
+    # Use 60-bar window for beta to better track current volatility regimes
+    beta_est = REGBETA(combined, mkt, 60)
+    residual = combined - (beta_est.shift(1) * mkt)
     
-    # 6. Persistence: EMA(126) for stability and to minimize turnover regularizer
-    # Aligning with 126-bar blocks to maximize Martin ratio stability
-    smoothed = EMA(residual, 126)
+    # 6. Persistence: 20-bar EMA to capture faster alpha signals
+    # Reducing window from 126 to 20 avoids masking transient but profitable signals
+    smoothed = EMA(residual, 20)
     
     # 7. Final ranking for cross-sectional stability
     return RANK(smoothed)
```

