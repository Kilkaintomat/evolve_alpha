# Фактор `767b1238` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Beta-residualization: compute trailing 250-bar beta for idiosyncratic focus
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Overnight gap reversal: structural MOEX signal
    # Normalizing by volatility (range) to reduce noise impact
    range_vol = (hi - lo).rolling(60).mean()
    overnight_gap = (op / SHIFT(c, 1)) - 1
    normalized_gap = overnight_gap / (range_vol.replace(0, 1e-6))
    
    # Liquidity exhaustion: abnormal turnover detects institutional flow changes
    avg_turnover = TS_MEAN(turnover, 60)
    liquidity_factor = turnover / (avg_turnover + 1e-9)
    
    # Combine idiosyncratic reversal with structural gap and liquidity filters
    # The reversal component is stabilized by a deep memory window
    reversal_component = beta_neutral_ret.rolling(60).min()
    raw_signal = (reversal_component - normalized_gap) * liquidity_factor
    
    # Apply DECAYLINEAR (250) to force long-term persistence and minimize churn
    # This addresses the high turnover penalty observed in the parent
    smoothed_signal = DECAYLINEAR(raw_signal, 250)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5928 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7690 | она же до штрафа за оборот |
| `rank_ic` | +0.0077 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.8932 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1281 | RankICIR на окне допуска |
| `sharpe_val` | +1.3608 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8886 | Calmar там же |
| `mdd_val` | +0.2683 | максимальная просадка там же |
| `b2_sharpe` | -1.1776 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3543 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0819 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.4772 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5713 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`d740ca76`; inspirations=`9f51479c`, `891fe145`

## Why this mutation
I am preserving the robust structural components of the high-fitness parent (beta-residualization, volatility scaling, microstructure signals) while integrating the liquidity-exhaustion and overnight-gap mechanisms suggested by the exploration insights. This hybrid approach maintains the stable ranking needed for low turnover while adding independent predictive features to improve the information horizon.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window to 250 bars to force long-term signal persistence and reduce turnover costs.** — High churn is the primary drag on fitness; lengthening the memory of the signal stabilizes the ranking and reduces the turnover penalty, allowing the factor to remain in the market without constant re-execution.
2. **Integrated an abnormal turnover ratio (turnover / rolling mean turnover) as a liquidity conditioning factor to suppress signals during periods of low activity.** — Abnormal volume/turnover helps identify when price movements are driven by temporary liquidity imbalances, allowing the model to filter for more robust, institutionally-driven regimes.
3. **Incorporated an overnight gap component, normalized by a 60-bar volatility measure, into the idiosyncratic signal.** — The overnight gap contains unique information not present in close-to-close returns; normalizing it by volatility ensures that the gap signal does not dominate simply due to high-variance days.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `767b1238` | 7 | evolved | +0.5928 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `66b503d3` | 6 | evolved | +0.8179 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f4527a45` | 1 | seed | -0.7651 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/66b503d3.py
+++ child/767b1238.py
@@ -1,41 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    op = panel['open'].unstack('secid')
+    hi = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    op = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # Calculate liquidity pressure proxy (VWAP vs price)
-    vwap = val / (vol + 1e-9)
-    liquidity_pressure = vwap / (adj_c + 1e-9)
-    
-    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
-    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
-    
-    # Beta-residualization: compute trailing 250-bar beta
+    # Beta-residualization: compute trailing 250-bar beta for idiosyncratic focus
     ret = adj_c / SHIFT(adj_c, 1) - 1
     beta = REGBETA(ret, mkt_ret, 250)
     beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Intraday microstructure signal: overnight gap reversal
-    # Measures the reaction to the overnight return jump
+    # Overnight gap reversal: structural MOEX signal
+    # Normalizing by volatility (range) to reduce noise impact
+    range_vol = (hi - lo).rolling(60).mean()
     overnight_gap = (op / SHIFT(c, 1)) - 1
+    normalized_gap = overnight_gap / (range_vol.replace(0, 1e-6))
     
-    # Combine idiosyncratic reversal with gap-reversal
-    # Signals are scaled by liquidity and volatility
-    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
-    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
+    # Liquidity exhaustion: abnormal turnover detects institutional flow changes
+    avg_turnover = TS_MEAN(turnover, 60)
+    liquidity_factor = turnover / (avg_turnover + 1e-9)
     
-    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # Combine idiosyncratic reversal with structural gap and liquidity filters
+    # The reversal component is stabilized by a deep memory window
+    reversal_component = beta_neutral_ret.rolling(60).min()
+    raw_signal = (reversal_component - normalized_gap) * liquidity_factor
+    
+    # Apply DECAYLINEAR (250) to force long-term persistence and minimize churn
+    # This addresses the high turnover penalty observed in the parent
+    smoothed_signal = DECAYLINEAR(raw_signal, 250)
     
     # Final cross-sectional ranking ensures stability for the long-only book
     return ZSCORE(smoothed_signal)
```

