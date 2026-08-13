# Фактор `4860fa5a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure Conviction: Price-Volume Correlation (60 days)
    # Captures alignment between price performance and trading activity
    pv_corr = TS_CORR(ret, volume, 60)
    
    # 2. Liquidity Surprise Component: VWAP-to-Close deviation
    # Identifies speculative excess; high divergence suggests institutional execution slippage
    liq_surprise = (c - vwap) / (c + 1e-9)
    
    # 3. Liquidity-Beta Interaction: Sensitivity to systemic market volume shocks
    vol_growth = (volume / volume.shift(1) - 1.0)
    mkt_vol_shock = vol_growth.mean(axis=1)
    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
    
    # 4. Composite Signal Construction: Non-linear interaction
    # Combine pv_corr and liq_surprise with a dampening of liq_beta
    # The interaction captures regimes where liquidity-driven drift is confirmed by volume
    raw_signal = ZSCORE(pv_corr * liq_surprise) - ZSCORE(liq_beta)
    
    # 5. Smoothing and Normalization: EMA(12) for higher responsiveness
    # Reduced span from 20 to 12 to target faster, more transient alpha signals
    smoothed_signal = EMA(raw_signal, 12)
    
    # Output cross-sectional rank for stable portfolio construction
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6993 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8795 | она же до штрафа за оборот |
| `rank_ic` | +0.0031 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7641 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0318 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1640 | RankICIR на окне допуска |
| `sharpe_val` | +0.9256 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1528 | Calmar там же |
| `mdd_val` | +0.3120 | максимальная просадка там же |
| `b2_sharpe` | +1.1171 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1659 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0091 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.0690 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9528 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`4f08f7e3`; explore=`db959d79`; inspirations=`41c23d0e`, `41babfed`

## Why this mutation
The signal was over-smoothed (autocorr 0.997), hindering alpha capture. I introduced a liquidity-surprise component using VWAP-to-close deviation and increased signal responsiveness by shortening the EMA window, aiming to improve RankICIR and recency-weighted returns.

## Insights used
- strategy_mutation [beneficial] [high]: Factor is too slow (autocorr 0.997). Reduce signal persistence by lowering EMA window or using shorter TS_CORR/REGBETA windows to capture more transient alpha, currently capped by over-smoothing.
- mechanism_expansion [beneficial] [high]: The liquidity-beta component uses simple REGBETA. Introduce 'liquidity-surprise' by integrating volume-weighted average price (VWAP) deviations from close to identify speculative excess vs. liquidity-driven price drift.

## Concrete changes from the parent
1. **Shortened the signal smoothing window and integrated a liquidity-surprise component.** — Decreased EMA span from 20 to 12 to reduce lag and improve responsiveness to short-term microstructure shifts. Added a VWAP-divergence term (c - vwap) / c to capture institutional execution slippage, providing a cleaner signal of liquidity imbalance than the previous raw liquidity-beta alone.
2. **Replaced simple signal subtraction with a flexible non-linear interaction term.** — Used interaction (pv_corr * liquidity_surprise) to allow the alpha to scale with both liquidity-driven price drift and volume conviction, reducing the rigid reliance on a linear ZSCORE combination.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4860fa5a` | 11 | evolved | +0.6993 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4f08f7e3` | 10 | evolved | +1.4894 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `08b9a653` | 5 | evolved | +2.4167 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6c171880` | 4 | evolved | +1.3759 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5b023ca6` | 3 | evolved | +2.0043 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4f08f7e3.py
+++ child/4860fa5a.py
@@ -1,43 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, SHIFT
+from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations
-    o = panel['open'].unstack('secid')
+    # Unstack core data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
     c = panel['close'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-
-    # 1. Microstructure Alpha: Intraday pressure normalized by high-low range
-    # Measures deviations from VWAP to identify potential mean reversion opportunities
-    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     
-    # 2. Volume-conditioned conviction signal
-    # Uses correlation between returns and traded value to capture liquidity flow persistence
-    # Rank-normalization limits the influence of outlier days in the volume data
-    conviction = RANK(TS_CORR(ret, val, 60))
+    # 1. Microstructure Conviction: Price-Volume Correlation (60 days)
+    # Captures alignment between price performance and trading activity
+    pv_corr = TS_CORR(ret, volume, 60)
     
-    # 3. Overnight Gap Component
-    # Captures overnight news sentiment impact, focusing on the gap magnitude
-    # RANK ensures this component is consistent with the other factors in the ensemble
-    gap = RANK((o - c_lag) / (c_lag + 1e-9))
+    # 2. Liquidity Surprise Component: VWAP-to-Close deviation
+    # Identifies speculative excess; high divergence suggests institutional execution slippage
+    liq_surprise = (c - vwap) / (c + 1e-9)
     
-    # 4. Composite Alpha Generation
-    # Combining components with weights favoring the conviction (volume-price) flow
-    # Rank-based ensemble ensures all components are on the same scale for addition
-    raw_signal = (0.3 * RANK(intraday_p)) + (0.5 * conviction) + (0.2 * gap)
+    # 3. Liquidity-Beta Interaction: Sensitivity to systemic market volume shocks
+    vol_growth = (volume / volume.shift(1) - 1.0)
+    mkt_vol_shock = vol_growth.mean(axis=1)
+    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
     
-    # 5. Signal Persistence
-    # Applying DECAYLINEAR(60) to ensure signal stability and reduce turnover costs
-    # A 60-day window emphasizes structural anomalies over intraday noise
-    smoothed = DECAYLINEAR(raw_signal, 60)
+    # 4. Composite Signal Construction: Non-linear interaction
+    # Combine pv_corr and liq_surprise with a dampening of liq_beta
+    # The interaction captures regimes where liquidity-driven drift is confirmed by volume
+    raw_signal = ZSCORE(pv_corr * liq_surprise) - ZSCORE(liq_beta)
     
-    # 6. Final Cross-sectional Normalization
-    # Returning ZSCORE maintains the cross-sectional ranking structure for the harness
-    return ZSCORE(smoothed)+    # 5. Smoothing and Normalization: EMA(12) for higher responsiveness
+    # Reduced span from 20 to 12 to target faster, more transient alpha signals
+    smoothed_signal = EMA(raw_signal, 12)
+    
+    # Output cross-sectional rank for stable portfolio construction
+    return RANK(smoothed_signal)
```

