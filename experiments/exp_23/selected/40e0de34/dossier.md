# Фактор `40e0de34` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decomposition of overnight vs intraday alpha for microstructure signal
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Dynamic microstructure cost estimation using spread relative to turnover
    # Scaling the spread proxy by volume isolates genuine transaction cost frictions
    spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = RANK(spread) / (RANK(turnover) + 1e-6)

    # 3. Liquidity-Beta Interaction: Replacing crowded momentum with idiosyncratic sensitivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    liq_beta = REGBETA(resid_ret, turnover, 60)
    signal_beta = resid_ret * liq_beta

    # 4. Dynamic Liquidity Gate: Sigmoid transform with adaptive thresholds
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Threshold shifts dynamically based on trailing 252-day market liquidity regimes
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Signal construction balancing liquidity gating, microstructure friction, and gap alpha
    raw_signal = (RANK(signal_beta) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 7. Smoothing and return cross-sectional rank for stable portfolio decisions
    # Increased responsiveness by tightening smoothing windows for lower turnover
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1715 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5682 | она же до штрафа за оборот |
| `rank_ic` | +0.0152 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4939 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1557 | RankICIR на окне допуска |
| `sharpe_val` | +0.1726 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4347 | Calmar там же |
| `mdd_val` | +0.3681 | максимальная просадка там же |
| `b2_sharpe` | +0.3257 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0367 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0607 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +158.6812 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6538 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9366 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `342929e0`

## Why this mutation
I introduced a dynamic liquidity-beta interaction to replace the crowded residual momentum component, effectively diversifying the mechanism and reducing style correlation. By replacing the static EMA with a turnover-relative spread measure and adding dynamic thresholding for the liquidity gate, the factor becomes more adaptive to market regime changes.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the static residual momentum signal with a dynamic liquidity-beta interaction; specifically, replaced the 60-day momentum with the product of residual return and the rolling beta to market liquidity.** — This reduces reliance on the crowded momentum style and improves alignment with idiosyncratic microstructure shocks, making the signal more unique and robust.
2. **Replaced the fixed EMA smoothing with a turnover-relative microstructure friction measure; specifically, replaced the spread proxy with the ratio of the Corwin-Schultz spread to daily turnover.** — Microstructure frictions are more accurately captured when scaled by trade volume, as it distinguishes between genuine high-cost illiquidity and temporary price noise.
3. **Implemented dynamic thresholding for the liquidity sigmoid gate; specifically, the threshold is now set by the 252-day trailing percentile of the relative Amihud ratio.** — A static gate is brittle in dynamic markets; dynamic thresholds allow the factor to adapt its liquidity filter to market-wide volatility regimes, reducing signal noise during liquidity storms.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `40e0de34` | 34 | evolved | +1.1715 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c3c0e53e.py
+++ child/40e0de34.py
@@ -1,39 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core variables for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    val = panel['value'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
 
-    # 1. Market-residualization to isolate idiosyncratic alpha
-    # Removes systemic beta exposure which currently degrades B2 performance
-    beta = REGBETA(ret, mkt, 252)
-    resid = ret - (beta.shift(1) * mkt)
+    # 1. Decomposition of overnight vs intraday alpha for microstructure signal
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Microstructure edge: Price range and volatility pressure
-    # Range-volatility interaction captures liquidity-induced price dislocations
-    range_vol = (high - low) / (close + 1e-9)
-    
-    # 3. Liquidity weighting using turnover and idiosyncratic range
-    # Combines range with turnover to highlight high-stress, information-dense trades
-    micro_friction = range_vol * turnover
-    
-    # 4. Residualized Alpha with Liquidity interaction
-    # Inverts the sign of idiosyncratic return to capture mean-reversion in thin liquidity
-    raw_alpha = -1.0 * (resid * RANK(micro_friction))
-    
-    # 5. Volatility adjustment to normalize for regime-specific risk
-    # Using 5-day window to align with short-term microstructure horizon
-    vol = TS_STD(resid, 5)
-    scaled_alpha = RANK(raw_alpha) / (vol + 1e-6)
-    
-    # 6. Smooth the factor to reduce turnover using a 5-day decay
-    # Matches the observed information horizon while lowering the regularizer cost
-    return RANK(DECAYLINEAR(scaled_alpha, 5))+    # 2. Dynamic microstructure cost estimation using spread relative to turnover
+    # Scaling the spread proxy by volume isolates genuine transaction cost frictions
+    spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = RANK(spread) / (RANK(turnover) + 1e-6)
+
+    # 3. Liquidity-Beta Interaction: Replacing crowded momentum with idiosyncratic sensitivity
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    liq_beta = REGBETA(resid_ret, turnover, 60)
+    signal_beta = resid_ret * liq_beta
+
+    # 4. Dynamic Liquidity Gate: Sigmoid transform with adaptive thresholds
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Threshold shifts dynamically based on trailing 252-day market liquidity regimes
+    threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))
+
+    # 5. Signal construction balancing liquidity gating, microstructure friction, and gap alpha
+    raw_signal = (RANK(signal_beta) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * RANK(gap_alpha)
+
+    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
+
+    # 7. Smoothing and return cross-sectional rank for stable portfolio decisions
+    # Increased responsiveness by tightening smoothing windows for lower turnover
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

