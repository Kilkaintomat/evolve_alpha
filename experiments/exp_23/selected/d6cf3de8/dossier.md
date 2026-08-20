# Фактор `d6cf3de8` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Decomposition of overnight and intraday alpha components
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Capture micro-friction via turnover-relative spread proxy
    # Uses range as a spread proxy weighted by turnover to isolate friction cost
    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = range_val * RANK(val)

    # 3. Residual Momentum with liquidity-beta adjustment
    # Interacting momentum with turnover to reduce style correlation with pure momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = resid_ret * RANK(val)
    alpha_core = 0.7 * RANK(momentum) + 0.3 * RANK(liq_beta)

    # 4. Dynamic Amihud liquidity thresholding (252-day percentile)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Define dynamic thresholds using rolling percentile to adapt to regime shifts
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Combined Signal with microstructure and gap components
    raw_signal = (alpha_core * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Volatility regime gate using Parkinson range volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final cross-sectional normalization and smoothing
    # EMA window reduced to 3 to increase responsiveness to regime shifts
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4727 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8387 | она же до штрафа за оборот |
| `rank_ic` | +0.0302 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2453 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0069 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2683 | RankICIR на окне допуска |
| `sharpe_val` | +1.3564 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8673 | Calmar там же |
| `mdd_val` | +0.2384 | максимальная просадка там же |
| `b2_sharpe` | +2.7266 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4585 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0910 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +146.3874 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7115 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `342929e0`

## Why this mutation
I am introducing a dynamic Amihud liquidity threshold based on a 252-day trailing percentile to improve adaptation to market-wide volatility regimes, replacing the static sigmoid gate. Additionally, I am replacing the simple 60-day residual momentum with a turnover-weighted liquidity-beta interaction to reduce style correlations and style_max_corr, which currently sits at a high 0.744.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced static liquidity gating with a dynamic, percentile-based thresholding of Amihud-relative metrics.** — This allows the factor to adapt to evolving market-wide liquidity regimes, preventing the signal from being suppressed or over-weighted during periods of changing market depth.
2. **Introduced a turnover-weighted liquidity-beta interaction to augment residual momentum.** — By interacting momentum with liquidity-sensitivity, we differentiate the signal from crowded style-momentum clones, thereby reducing style_max_corr and improving unique alpha generation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d6cf3de8` | 34 | evolved | +2.4727 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c3c0e53e.py
+++ child/d6cf3de8.py
@@ -1,39 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core variables for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Market-residualization to isolate idiosyncratic alpha
-    # Removes systemic beta exposure which currently degrades B2 performance
-    beta = REGBETA(ret, mkt, 252)
-    resid = ret - (beta.shift(1) * mkt)
+    # 1. Decomposition of overnight and intraday alpha components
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
-    return RANK(DECAYLINEAR(scaled_alpha, 5))+    # 2. Capture micro-friction via turnover-relative spread proxy
+    # Uses range as a spread proxy weighted by turnover to isolate friction cost
+    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = range_val * RANK(val)
+
+    # 3. Residual Momentum with liquidity-beta adjustment
+    # Interacting momentum with turnover to reduce style correlation with pure momentum
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = resid_ret * RANK(val)
+    alpha_core = 0.7 * RANK(momentum) + 0.3 * RANK(liq_beta)
+
+    # 4. Dynamic Amihud liquidity thresholding (252-day percentile)
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Define dynamic thresholds using rolling percentile to adapt to regime shifts
+    threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))
+
+    # 5. Combined Signal with microstructure and gap components
+    raw_signal = (alpha_core * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+
+    # 6. Volatility regime gate using Parkinson range volatility
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 7. Final cross-sectional normalization and smoothing
+    # EMA window reduced to 3 to increase responsiveness to regime shifts
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

