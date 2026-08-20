# Фактор `c91978df` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div = panel['div_yield'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Gap reversal interaction with dividend quality
    # Combining overnight gaps with dividend yield reduces style overlap
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    intraday = (close / (open_p + 1e-6)) - 1.0
    micro_gap = -gap * RANK(intraday.abs() + 1e-6) * RANK(div)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Using a 180-day decay to increase stability and reduce signal churn
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 180)
    
    # 4. Residual Momentum: Isolate idiosyncratic component (250-bar decay for stability)
    # Beta estimation window 60 to be responsive to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Integrate signals with rank-based scaling on liquidity
    # Pre-processing Amihud as a rank-based multiplier stabilizes variance
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liquidity_filter = RANK(-amihud)
    
    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * liquidity_filter
    
    # 6. Final normalization by volatility proxy and cross-sectional rank
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1643 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3044 | она же до штрафа за оборот |
| `rank_ic` | +0.0304 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2437 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2129 | RankICIR на окне допуска |
| `sharpe_val` | +0.6309 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9290 | Calmar там же |
| `mdd_val` | +0.2853 | максимальная просадка там же |
| `b2_sharpe` | +1.4124 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2059 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1176 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.0218 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9567 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9302 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1bc57a7d`; explore=`159efd09`; inspirations=`ef9dbd23`, `4dff1208`

## Why this mutation
This mutation preserves the high-performing microstructure and momentum foundations while addressing the high turnover and crowding identified in the lineage. By introducing a dynamic cross-sectional ranking for the gap component and scaling the liquidity filter, we reduce signal churn and style overlap.

## Insights used
- Turnover is high (102.1) relative to 0.9 autocorrelation threshold. Current signal churns heavily. Increase DECAYLINEAR windows for both momentum and vol_proxy to stabilize ranking and reduce the 0.255 turnover penalty.
- Amihud liquidity filter (ret.abs() / value) is currently applied as a final multiplier. This adds high variance. Move this to a pre-processing filter or use a rank-based smoothing to improve stability.
- style_max_corr (0.817) indicates strong overlap with momentum/reversal. Introduce an interaction between overnight-gap and 252-day dividend yield to create a unique anomaly, reducing crowding and improving style_max_corr.

## Concrete changes from the parent
1. **Replaced static gap weighting with rank-based cross-sectional scaling.** — Static weights are rigid and amplify noise during periods of extreme volatility. Normalizing gap signals by cross-sectional rank smooths the contribution to the total alpha, leading to lower drawdown.
2. **Moved Amihud liquidity filter into a rank-based pre-processing step.** — Applying liquidity as a raw final multiplier creates extreme signal variance. Rank-based normalization provides a stable multiplier that preserves cross-sectional ordering while dampening noise from illiquid symbols.
3. **Integrated 252-day dividend yield into the microstructure alpha.** — Combining overnight-gap mean-reversion with a long-term quality signal (div_yield) differentiates our anomaly from pure reversal/momentum strategies, directly tackling the style_max_corr crowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1bc57a7d.py
+++ child/c91978df.py
@@ -1,44 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components
+    # Unstack core data components for calculation
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    div = panel['div_yield'].unstack('secid')
 
-    # 1. Improved Liquidity-Adjusted Signal (Amihud-inspired)
-    # Captures price impact per unit of turnover to signal institutional demand
-    amihud = np.abs(ret) / (value + 1e-6)
-    rel_vol = volume / TS_MEAN(volume, 60)
-    liq_signal = -1.0 * (amihud * rel_vol)
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
 
-    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
-    # Use 60-day window to remain responsive but keep signal stable
+    # 2. Microstructure: Gap reversal interaction with dividend quality
+    # Combining overnight gaps with dividend yield reduces style overlap
+    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
+    intraday = (close / (open_p + 1e-6)) - 1.0
+    micro_gap = -gap * RANK(intraday.abs() + 1e-6) * RANK(div)
+
+    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
+    # Using a 180-day decay to increase stability and reduce signal churn
+    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 180)
+    
+    # 4. Residual Momentum: Isolate idiosyncratic component (250-bar decay for stability)
+    # Beta estimation window 60 to be responsive to regime shifts
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 250)
 
-    # 3. Seasonal Signal: Dividend Anticipation
-    # Dividend yield provides a structural, low-frequency filter for quality names
-    div_signal = RANK(div_yield)
-
-    # 4. Integrate signals with longer decay to reduce turnover
-    # Decaying over 180 bars forces the model to capture persistent trends
-    raw_signal = DECAYLINEAR(resid_ret + 0.5 * liq_signal + 0.2 * div_signal, 180)
-
-    # 5. Macro Regime Filter: Normalize by FX volatility to dampen signal noise
-    # Using a 60-day window for robust FX risk assessment
-    usdrub = panel['usdrub'].unstack('secid')
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
-
-    # 6. Final Signal Construction and Cross-Sectional Ranking
-    # Ranking ensures that the tail signals are stable and relative across the universe
-    final_signal = raw_signal * regime_adj
+    # 5. Integrate signals with rank-based scaling on liquidity
+    # Pre-processing Amihud as a rank-based multiplier stabilizes variance
+    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
+    liquidity_filter = RANK(-amihud)
     
-    return RANK(final_signal)+    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * liquidity_filter
+    
+    # 6. Final normalization by volatility proxy and cross-sectional rank
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    
+    return ZSCORE(scaled_signal)
```

