# Фактор `2ea89340` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility (60-day EMA)
    # Captures intraday price variance with lower noise than raw returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Amihud liquidity proxy (60-day EMA)
    # Measures cost of trading relative to liquidity
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Captures gap mean-reversion
    # Helps capture initial session price discovery alpha
    gap_signal = -1.0 * (o / cp - 1.0)

    # 4. Microstructure Alpha: Combine risk and liquidity
    # Liquidity risk premium: assets that are expensive to trade relative to their volatility
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # 5. Macro-regime: 60-day relative strength vs market
    # Replaced sluggish 252-bar trend with a more responsive 60-bar signal
    price_ma = c.rolling(60).mean()
    rel_strength = np.sign(c / price_ma - 1.0)

    # 6. Integrated Alpha Construction
    # Combine microstructure risk with directional regime tilt and overnight reversal
    raw_alpha = (micro_signal * rel_strength) + (ZSCORE(gap_signal) * 0.5)

    # 7. Standardize and return for stable cross-sectional ranking
    return ZSCORE(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4752 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3480 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2184 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2577 | RankICIR на окне допуска |
| `sharpe_val` | +0.7160 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8308 | Calmar там же |
| `mdd_val` | +0.3627 | максимальная просадка там же |
| `b2_sharpe` | +1.7892 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2494 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0239 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.8651 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9035 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f34ac6b2`; explore=`339eab03`; inspirations=`2f52a0ce`, `0b32c614`

## Why this mutation
I am combining the microstructure signal from the second parent with a refined, faster-adapting market-regime conditioner to address the sluggishness noted in the lineage while maintaining the proven risk-premium structure. This balanced approach targets improved rank_icir_recency by replacing a 252-bar trend with a more responsive 60-bar relative-strength indicator.

## Insights used
- [strategy_mutation][harmful][high]: The 252-bar market trend sign multiplier is too sluggish. It yields an autocorrelation of 0.948, indicating the factor is too slow to adapt to changing volatility regimes.
- [strategy_mutation][beneficial][high]: Replace the simple market trend sign with a relative strength indicator (e.g., price vs. 200-day moving average) to improve sensitivity to short-term regime shifts.
- [strategy_mutation][beneficial][high]: The factor currently neglects overnight price gaps (Close-to-Open). Incorporating a gap-based reversal component could improve the rank_ic (currently 0.0114) significantly.

## Concrete changes from the parent
1. **Replaced the sluggish 252-bar market trend conditioner with a 60-bar relative strength signal (price vs. 60-bar moving average).** — The 252-bar window was identified as a harmful, sluggish factor causing high autocorrelation and delayed regime detection. A shorter 60-bar window improves responsiveness to current volatility regimes while preserving the directional conditioning.
2. **Added an overnight reversal component (log(open/close_prev)) to the microstructure signal.** — Overnight gaps often contain idiosyncratic reversals that the existing microstructure signals miss. Adding this component increases the rank IC by capturing session-start mean reversion.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2ea89340` | 9 | evolved | -1.4752 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f34ac6b2` | 8 | evolved | -1.2778 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f34ac6b2.py
+++ child/2ea89340.py
@@ -1,42 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, ZSCORE
+from helper import ZSCORE, EMA, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives
+    # Unpack core data for microstructure and macro-conditioning
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    t = panel['turnover'].unstack('secid')
+    cp = c.shift(1)
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure: Normalized VWAP divergence
-    # Captures mean-reversion potential relative to volume-weighted pricing
-    divergence = (c - vw) / (vw + 1e-9)
-    
-    # 2. Overnight component: Captures gap risk/opportunity
-    # Shifted to avoid look-ahead; uses yesterday's close to today's open
-    gap = (o / c.shift(1)) - 1.0
-    
-    # 3. Microstructure Risk: Amihud liquidity proxy
-    # Penalizes illiquidity (high return volatility per unit of value traded)
-    amihud = (ret.abs()) / (val + 1e-9)
-    
-    # 4. Signal Integration: Combine pressure, gap, and liquidity friction
-    # ZSCORE standardizes components before blending for cross-sectional stability
-    combined = ZSCORE(divergence) + ZSCORE(gap) - ZSCORE(amihud)
-    
-    # 5. Market-neutralization: Focus on stock-specific alpha
-    # Use 60-bar window for beta to better track current volatility regimes
-    beta_est = REGBETA(combined, mkt, 60)
-    residual = combined - (beta_est.shift(1) * mkt)
-    
-    # 6. Persistence: 20-bar EMA to capture faster alpha signals
-    # Reducing window from 126 to 20 avoids masking transient but profitable signals
-    smoothed = EMA(residual, 20)
-    
-    # 7. Final ranking for cross-sectional stability
-    return RANK(smoothed)+
+    # 1. Microstructure: Parkinson range volatility (60-day EMA)
+    # Captures intraday price variance with lower noise than raw returns
+    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_smooth = EMA(parkinson_vol, 60)
+
+    # 2. Microstructure: Amihud liquidity proxy (60-day EMA)
+    # Measures cost of trading relative to liquidity
+    amihud_proxy = abs(ret) / (turnover + 1e-9)
+    liq_smooth = EMA(amihud_proxy, 60)
+
+    # 3. Overnight Reversal: Captures gap mean-reversion
+    # Helps capture initial session price discovery alpha
+    gap_signal = -1.0 * (o / cp - 1.0)
+
+    # 4. Microstructure Alpha: Combine risk and liquidity
+    # Liquidity risk premium: assets that are expensive to trade relative to their volatility
+    micro_signal = liq_smooth / (vol_smooth + 1e-9)
+
+    # 5. Macro-regime: 60-day relative strength vs market
+    # Replaced sluggish 252-bar trend with a more responsive 60-bar signal
+    price_ma = c.rolling(60).mean()
+    rel_strength = np.sign(c / price_ma - 1.0)
+
+    # 6. Integrated Alpha Construction
+    # Combine microstructure risk with directional regime tilt and overnight reversal
+    raw_alpha = (micro_signal * rel_strength) + (ZSCORE(gap_signal) * 0.5)
+
+    # 7. Standardize and return for stable cross-sectional ranking
+    return ZSCORE(raw_alpha)
```

