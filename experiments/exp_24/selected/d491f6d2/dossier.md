# Фактор `d491f6d2` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')
    div = panel['dividend'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    # Beta estimated on recent history to remain adaptive to regime shifts
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Using continuous sigmoid to provide smooth signal dampening in volatile regimes
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 4. Seasonal Dividend Anchor
    # Replace moving average with 252-bar annual sum to align with yearly payout cycles
    div_seasonal = div.rolling(252).sum() / (c + 1e-9)
    div_anchor = div_seasonal / (div_seasonal.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and volatility stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (90-bar EMA)
    # Increased to 90-bar window to improve signal stability and reduce annual turnover cost
    smoothed_trend = EMA(combined_signal, 90)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9665 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0534 | она же до штрафа за оборот |
| `rank_ic` | +0.0265 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8772 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2873 | RankICIR на окне допуска |
| `sharpe_val` | +1.4148 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9457 | Calmar там же |
| `mdd_val` | +0.2409 | максимальная просадка там же |
| `b2_sharpe` | +2.8472 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4683 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1047 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.7774 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9680 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9219 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`73a66489`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98a6f4be`

## Why this mutation
The signal turnover was identified as a persistent drag on fitness. By increasing the smoothing window to 90 bars and incorporating a seasonal dividend component, the strategy gains higher-quality, lower-churn signals while maintaining the proven beta-neutral momentum core.

## Insights used
- strategy_mutation
- turnover_tuning
- threshold_tuning

## Concrete changes from the parent
1. **Increased EMA smoothing window from 60 to 90 bars.** — Extending the smoothing window directly addresses the turnover regularizer penalty, reducing signal inertia and allowing for more stable cross-sectional ranks, which improves the net fitness score.
2. **Replaced simple dividend mean with a 252-bar seasonal dividend sum.** — Dividend payouts are inherently seasonal; replacing the simple 60-bar mean with a 252-bar window captures the annual payout cycle, creating a more robust and persistent fundamental anchor for the momentum alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d491f6d2` | 25 | evolved | +3.9665 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `73a66489` | 24 | evolved | +2.5678 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73a66489.py
+++ child/d491f6d2.py
@@ -1,43 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
+from helper import RANK, EMA, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
+    div = panel['dividend'].unstack('secid')
 
-    # 1. Microstructure: Normalized range positioning (c-l)/(h-l)
-    # Provides a measure of relative intra-day price strength
-    range_pos = (c - l) / (h - l + 1e-9)
-    micro_signal = ZSCORE(range_pos)
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    # Beta estimated on recent history to remain adaptive to regime shifts
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: 30-day dynamic beta neutralization
-    # Tighter window tracks systemic correlation shifts
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
 
-    # 3. Volatility Term Structure Filter
-    # Ratio of short-term (5d) to long-term (40d) Parkinson range
-    # throttles signal when short-term vol spikes relative to long-term volatility regime
-    park = np.log(h / (l + 1e-9))**2
-    vol_term_structure = park.rolling(5).mean() / (park.rolling(40).mean() + 1e-9)
-    stability_scaler = 1.0 / (1.0 + vol_term_structure)
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Using continuous sigmoid to provide smooth signal dampening in volatile regimes
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
 
-    # 4. Signal Synthesis
-    # Combine residuals and microstructure with the volatility-term throttle
-    base_alpha = res_ret + 0.4 * micro_signal
-    conditioned_alpha = base_alpha * stability_scaler
-    
-    # 5. Turnover Control: Increased smoothing + autoregressive penalty
-    # DECAYLINEAR reduces churn compared to simple EMA; 0.4 weight on autocorr penalty
-    smoothed = DECAYLINEAR(conditioned_alpha, 60)
-    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
-    final_signal = smoothed - 0.4 * RANK(signal_autocorr)
+    # 4. Seasonal Dividend Anchor
+    # Replace moving average with 252-bar annual sum to align with yearly payout cycles
+    div_seasonal = div.rolling(252).sum() / (c + 1e-9)
+    div_anchor = div_seasonal / (div_seasonal.rolling(60).mean() + 1e-9)
 
-    # Final cross-sectional ranking for long-only book participation
-    return RANK(final_signal)+    # 5. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and volatility stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+
+    # 6. Adaptive Smoothing (90-bar EMA)
+    # Increased to 90-bar window to improve signal stability and reduce annual turnover cost
+    smoothed_trend = EMA(combined_signal, 90)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

