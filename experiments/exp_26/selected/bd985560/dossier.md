# Фактор `bd985560` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack indicators for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_v = panel['value'].groupby('begin').sum().rolling(20).mean() # Market turnover as macro liquidity proxy

    # 1. Microstructure: Overnight gap for short-term sentiment
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: Divergence between close and VWAP
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Liquidity-Beta Filter: Correlation of volume to market-wide turnover
    # Helps isolate stocks sensitive to systemic microstructure shocks
    liq_beta = CORR(v, mkt_v.reindex(c.index, axis=0), 20)
    
    # 4. Composite: Combine gap and intraday pressure with liquidity sensitivity
    # Weight gap higher as it is a pure microstructure signal
    raw_alpha = (gap * 0.6 + intraday * 0.4) * (1 + liq_beta)
    
    # 5. Smoothing: Increased span to 40 to satisfy turnover constraints
    smoothed = EMA(raw_alpha, 40)
    
    # 6. Volatility-normalized rank penalty to force stability
    # Dividing by TS_STD makes the penalty adaptive to regime-specific volatility
    z_signal = ZSCORE(smoothed)
    signal_diff = z_signal - SHIFT(z_signal, 1)
    vol_adj_penalty = signal_diff / (TS_STD(z_signal, 20) + 1e-9)
    
    # Final signal constrained by adaptive turnover penalty
    return z_signal - 0.3 * RANK(vol_adj_penalty)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2259 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3459 | она же до штрафа за оборот |
| `rank_ic` | +0.0106 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9538 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.1103 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1260 | RankICIR на окне допуска |
| `sharpe_val` | +1.4373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7444 | Calmar там же |
| `mdd_val` | +0.3089 | максимальная просадка там же |
| `b2_sharpe` | +3.1502 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5706 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0474 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.0011 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9597 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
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

**Parents:** exploit=`efd33ac7`; explore=`5e94e363`; inspirations=`da075b88`, `5f5de88a`

## Why this mutation
I integrated a liquidity-beta component to filter for systemic microstructure shocks and replaced the rigid rank penalty with a volatility-normalized adjustment. This targets high turnover and signal noise, addressing the inconsistent performance (martin_recency) observed in the lineage while maintaining the effective microstructure-composite mechanism.

## Insights used
- turnover_optimization
- mechanics_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-beta filter by calculating the correlation between individual stock volume and market-wide turnover.** — This filters out stocks whose intraday pressure is driven solely by noise vs. systemic liquidity shifts, improving the signal-to-noise ratio in the beta-neutral book.
2. **Replaced the brittle rank-change penalty with a volatility-weighted adjustment using TS_STD.** — Normalizing the signal change by its own volatility ensures that the turnover-reduction mechanism scales appropriately with market conditions instead of using a rigid 0.2 constant.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bd985560` | 5 | evolved | +0.2259 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/efd33ac7.py
+++ child/bd985560.py
@@ -1,30 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA
+from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for vectorization
+    # Unstack indicators for vectorization
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c_lag = SHIFT(c, 1)
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_v = panel['value'].groupby('begin').sum().rolling(20).mean() # Market turnover as macro liquidity proxy
+
+    # 1. Microstructure: Overnight gap for short-term sentiment
+    gap = (o / SHIFT(c, 1)) - 1
     
-    # 1. Slow Trend: 60-day return to capture structural price diffusion
-    # This provides a persistent anchor for the alpha
-    trend = (c / SHIFT(c, 60)) - 1
+    # 2. Intraday Pressure: Divergence between close and VWAP
+    intraday = (c / (vwap + 1e-12)) - 1
     
-    # 2. Microstructure: Overnight gap captures short-term sentiment
-    # Use open/close relation to avoid look-ahead and measure liquidity gaps
-    gap = (o / c_lag) - 1
+    # 3. Liquidity-Beta Filter: Correlation of volume to market-wide turnover
+    # Helps isolate stocks sensitive to systemic microstructure shocks
+    liq_beta = CORR(v, mkt_v.reindex(c.index, axis=0), 20)
     
-    # 3. Composite Signal: Combine slow trend and fast gap
-    # We mix these to capture both directional (trend) and mean-reverting (gap) effects
-    # The trend acts as a sign direction for the mean-reversion alpha
-    raw_signal = trend + gap
+    # 4. Composite: Combine gap and intraday pressure with liquidity sensitivity
+    # Weight gap higher as it is a pure microstructure signal
+    raw_alpha = (gap * 0.6 + intraday * 0.4) * (1 + liq_beta)
     
-    # 4. Long-window smoothing: 40-day EMA drastically reduces turnover
-    # This targets the signal_turnover_ann penalty by forcing stability
-    smoothed = EMA(raw_signal, span=40)
+    # 5. Smoothing: Increased span to 40 to satisfy turnover constraints
+    smoothed = EMA(raw_alpha, 40)
     
-    # 5. Return cross-sectional rank for beta-neutral book construction
-    # ZSCORE aligns the signal for the projection-based fitness metrics
-    return smoothed.rank(axis=1, pct=True).subtract(0.5)+    # 6. Volatility-normalized rank penalty to force stability
+    # Dividing by TS_STD makes the penalty adaptive to regime-specific volatility
+    z_signal = ZSCORE(smoothed)
+    signal_diff = z_signal - SHIFT(z_signal, 1)
+    vol_adj_penalty = signal_diff / (TS_STD(z_signal, 20) + 1e-9)
+    
+    # Final signal constrained by adaptive turnover penalty
+    return z_signal - 0.3 * RANK(vol_adj_penalty)
```

