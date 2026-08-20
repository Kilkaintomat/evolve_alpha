# Фактор `c3c0e53e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core variables for cross-sectional analysis
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Market-residualization to isolate idiosyncratic alpha
    # Removes systemic beta exposure which currently degrades B2 performance
    beta = REGBETA(ret, mkt, 252)
    resid = ret - (beta.shift(1) * mkt)

    # 2. Microstructure edge: Price range and volatility pressure
    # Range-volatility interaction captures liquidity-induced price dislocations
    range_vol = (high - low) / (close + 1e-9)
    
    # 3. Liquidity weighting using turnover and idiosyncratic range
    # Combines range with turnover to highlight high-stress, information-dense trades
    micro_friction = range_vol * turnover
    
    # 4. Residualized Alpha with Liquidity interaction
    # Inverts the sign of idiosyncratic return to capture mean-reversion in thin liquidity
    raw_alpha = -1.0 * (resid * RANK(micro_friction))
    
    # 5. Volatility adjustment to normalize for regime-specific risk
    # Using 5-day window to align with short-term microstructure horizon
    vol = TS_STD(resid, 5)
    scaled_alpha = RANK(raw_alpha) / (vol + 1e-6)
    
    # 6. Smooth the factor to reduce turnover using a 5-day decay
    # Matches the observed information horizon while lowering the regularizer cost
    return RANK(DECAYLINEAR(scaled_alpha, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5497 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7860 | она же до штрафа за оборот |
| `rank_ic` | +0.0195 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7513 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1278 | RankICIR на окне допуска |
| `sharpe_val` | +0.1638 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4662 | Calmar там же |
| `mdd_val` | +0.3392 | максимальная просадка там же |
| `b2_sharpe` | -0.9167 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1320 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0078 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.4866 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8923 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdd691d9`; explore=`d30d3a36`; inspirations=`342dcb53`, `3ca67649`

## Why this mutation
The current reversal strategy is overly crowded and suffers from high turnover due to inefficient microstructure modeling. By incorporating a beta-residualization step (to isolate stock-specific skill) and switching to a volume-weighted range-based liquidity interaction, I am forcing the mechanism away from generic reversal to a more robust, idiosyncratic signal structure.

## Insights used
- [strategy_mutation][harmful][high]: The current mechanism is a style clone (style_max_corr 0.912) of standard reversal. Replace the simple reversal and Amihud ratio with a volume-weighted price-gap analysis to improve uniqueness and alpha.
- [strategy_mutation][harmful][high]: The B2_sharpe (-0.688) confirms the beta-neutral performance is poor. Introduce an explicit market-residualization step using REGBETA(ret, mkt_ret, 252) to remove systematic risk before calculating alpha.
- [strategy_mutation][beneficial][medium]: Improve the microstructure edge by replacing simple RANK(Amihud) with an interaction between intra-day price range (High-Low/Close) and turnover to better capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated an explicit market-residualization step using REGBETA to isolate idiosyncratic alpha.** — The B2_sharpe metrics indicated that our previous signals were contaminated by market noise; residualizing against the market (mkt_ret) corrects this, aligning our alpha with the specific long-only book objective.
2. **Replaced simple reversal with a non-linear interaction between volatility, liquidity, and price-volume gaps.** — Simple reversal is crowded and inefficient; interacting the High-Low range with turnover (a measure of liquidity stress) captures idiosyncratic microstructure friction that pure reversal signals ignore, reducing style correlation with canonical benchmarks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fdd691d9.py
+++ child/c3c0e53e.py
@@ -1,35 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, EMA
+from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core price and volume data
-    close = panel['adj_close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstack core variables for cross-sectional analysis
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Overnight Gap component: Captures overnight sentiment/information
-    # This is distinct from intraday momentum and reduces style correlation
-    gap = (close / open_p - 1)
+    # 1. Market-residualization to isolate idiosyncratic alpha
+    # Removes systemic beta exposure which currently degrades B2 performance
+    beta = REGBETA(ret, mkt, 252)
+    resid = ret - (beta.shift(1) * mkt)
 
-    # 2. VWAP Divergence: Measures microstructure dislocation from volume-weighted price
-    div = (close / vwap - 1)
-
-    # 3. Abnormal Volume: Identify liquidity shocks (ratio of current volume to 20-day EMA)
-    # This acts as a conviction weight for the signal
-    avg_vol = EMA(vol, 20)
-    abnormal_vol = vol / (avg_vol + 1e-9)
-
-    # 4. Integrate components: Signal = (Gap + Divergence) * Volume intensity
-    # This hybrid signal structure exploits information in both overnight and intraday phases
-    combined = (gap + div) * abnormal_vol
-
-    # 5. Smooth with 20-day DECAYLINEAR to improve responsiveness vs the previous 60-day lag
-    # This significantly increases signal fluidity and captures short-term alpha decay
-    smoothed = DECAYLINEAR(combined, 20)
-
-    # 6. Final cross-sectional ZSCORE to standardize output
-    # Ensures market neutrality and robustness to cross-sectional outliers
-    return ZSCORE(smoothed)+    # 2. Microstructure edge: Price range and volatility pressure
+    # Range-volatility interaction captures liquidity-induced price dislocations
+    range_vol = (high - low) / (close + 1e-9)
+    
+    # 3. Liquidity weighting using turnover and idiosyncratic range
+    # Combines range with turnover to highlight high-stress, information-dense trades
+    micro_friction = range_vol * turnover
+    
+    # 4. Residualized Alpha with Liquidity interaction
+    # Inverts the sign of idiosyncratic return to capture mean-reversion in thin liquidity
+    raw_alpha = -1.0 * (resid * RANK(micro_friction))
+    
+    # 5. Volatility adjustment to normalize for regime-specific risk
+    # Using 5-day window to align with short-term microstructure horizon
+    vol = TS_STD(resid, 5)
+    scaled_alpha = RANK(raw_alpha) / (vol + 1e-6)
+    
+    # 6. Smooth the factor to reduce turnover using a 5-day decay
+    # Matches the observed information horizon while lowering the regularizer cost
+    return RANK(DECAYLINEAR(scaled_alpha, 5))
```

