# Фактор `c3d62c68` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Capture microstructure anomaly: VWAP to Close ratio indicates potential intraday reversal
    # Liquidity-conditioned mechanism: stocks trading significantly above VWAP are often overextended
    raw_signal = vwap / c
    
    # 2. Smooth signal with EMA to reduce churn and improve signal persistence
    # Prevents high-frequency noise from dominating the ranking
    smoothed_signal = EMA(raw_signal, 10)
    
    # 3. Residualize against market returns to isolate stock-specific alpha
    # Estimate beta over 250 bars and subtract market exposure
    # This addresses the negative B2_net_pnl bottleneck identified in parents
    beta = REGBETA(smoothed_signal, mkt, 250)
    residual_signal = smoothed_signal - beta.shift(1) * mkt
    
    # 4. Cross-sectional normalization to ensure stable ranking distribution
    # ZSCORE improves sensitivity to the tails of the distribution
    return ZSCORE(residual_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0674 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8672 | она же до штрафа за оборот |
| `rank_ic` | +0.0187 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +12.6596 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1712 | RankICIR на окне допуска |
| `sharpe_val` | -0.0718 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0968 | Calmar там же |
| `mdd_val` | +0.4441 | максимальная просадка там же |
| `b2_sharpe` | -3.3820 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6736 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0045 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1173.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8035 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `130b06e1`

## Why this mutation
I synthesized the momentum-based logic of Parent 1 with the liquidity-sensitive VWAP-to-Close mechanism inspired by Parent 2's insights, while applying beta-residualization to address the identified performance bottleneck. The new factor utilizes a multi-factor approach (VWAP-to-Close ratio smoothed by a 10-bar EMA) to improve information persistence and reduce the excessive turnover observed in the parents.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion
- performance_bottleneck

## Concrete changes from the parent
1. **Incorporated a VWAP-to-Close ratio mechanism to capture microstructure-driven reversal anomalies.** — Replacing pure price momentum with a liquidity-aware price-volume interaction (VWAP/Close) helps differentiate the alpha from crowded style anchors and exploits MOEX-specific intraday liquidity patterns.
2. **Applied beta-residualization to the factor output using rolling REGBETA estimation.** — The B2 metrics for both parents indicated high market sensitivity; by neutralizing the factor against IMOEX returns, we force the ranking to capture stock-specific skill rather than broad market beta.
3. **Introduced a 10-bar EMA to smooth the factor signal and reduce turnover regularizer impact.** — High autocorrelation and turnover in prior models indicated unstable rankings; smoothing the signal improves stability and reduces the transaction cost drag on long-only performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c3d62c68` | 2 | evolved | -1.0674 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/c3d62c68.py
@@ -1,13 +1,27 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract necessary price, volume, and market data for residualization
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Capture microstructure anomaly: VWAP to Close ratio indicates potential intraday reversal
+    # Liquidity-conditioned mechanism: stocks trading significantly above VWAP are often overextended
+    raw_signal = vwap / c
+    
+    # 2. Smooth signal with EMA to reduce churn and improve signal persistence
+    # Prevents high-frequency noise from dominating the ranking
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # 3. Residualize against market returns to isolate stock-specific alpha
+    # Estimate beta over 250 bars and subtract market exposure
+    # This addresses the negative B2_net_pnl bottleneck identified in parents
+    beta = REGBETA(smoothed_signal, mkt, 250)
+    residual_signal = smoothed_signal - beta.shift(1) * mkt
+    
+    # 4. Cross-sectional normalization to ensure stable ranking distribution
+    # ZSCORE improves sensitivity to the tails of the distribution
+    return ZSCORE(residual_signal)
```

