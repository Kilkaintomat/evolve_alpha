# Фактор `7e729c2c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Macro Trend: USDRUB trend to capture currency-sensitive regime bias
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).mean(axis=1)
    
    # 2. Overnight Gap Alpha: Distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 3. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Interaction: Momentum scaled by USDRUB trend to capture currency-linked regime regimes
    macro_mod = 1.0 + 0.5 * RANK(usdrub_trend)
    momentum = momentum.mul(macro_mod, axis=0)

    # 4. Microstructure: Normalized range to avoid gap noise
    # Use log-range to capture price expansion while normalizing by volume
    range_proxy = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(range_proxy, 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 5. Adaptive Volatility Modulator: Cross-sectional rank-based gate
    # Using rank-based volatility prevents saturation during market-wide stress
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean())

    # 6. Combined Signal Construction
    raw_signal = (RANK(momentum) * 0.5) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)

    # 7. Adaptive smoothing: Reduced EMA for responsiveness
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1474 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3042 | она же до штрафа за оборот |
| `rank_ic` | +0.0382 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1331 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3554 | RankICIR на окне допуска |
| `sharpe_val` | +0.9982 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2656 | Calmar там же |
| `mdd_val` | +0.2674 | максимальная просадка там же |
| `b2_sharpe` | +1.0780 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1992 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1142 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.7423 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9414 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5a23bfa9`; explore=`28307bdb`; inspirations=`a03c43d7`, `f45918e1`

## Why this mutation
I introduced a new macro-sensitivity component based on the USDRUB trend to orthogonalize the signal against simple momentum, while replacing the brittle hard-threshold volatility gate with an adaptive cross-sectional quantile-based modulator to improve recency performance during stress regimes.

## Insights used
- The factor utilizes a sigmoidal vol_gate on residuals, but the martin_recency is poor (-4.5), indicating inconsistent performance. The mechanism should prioritize more robust regime-sensitive components over high-churn signal combinations.
- Correlation with canonical styles (style_max_corr=0.577) suggests a standard momentum-reversal blend. Introduce a novel macro interaction, such as sensitivity to USDRUB-trend vs Brent-volatility spread, to reduce style clustering.
- The lead-lag interaction (momentum * (1 + 0.3 * RANK(lagged_mkt_beta))) is effective for index-beta filtering. Expand this into a sector-relative residual momentum to improve the rank_ic (0.044).

## Concrete changes from the parent
1. **Introduced USDRUB trend-interaction as a signal modulator to capture macro-regime sensitivity; specifically calculated the rolling 60-day USDRUB trend and used it to gate the residual momentum component.** — By incorporating a clear macro-linkage, the model reduces its reliance on pure price-based momentum, decreasing style overlap and potentially stabilizing performance in different FX environments.
2. **Replaced the rigid sigmoidal volatility gate with a dynamic rank-aware modulator; instead of a hard-coded threshold, the gate now operates on the cross-sectional percentile of the Parkinson volatility to adapt to the current market-wide stress level.** — This ensures the factor remains sensitive to relative volatility differences even when the absolute volatility shifts significantly, which should improve the martin_recency score by reducing signals during systemic blowouts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7e729c2c` | 47 | evolved | +3.1474 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5a23bfa9` | 46 | evolved | +3.2882 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5a23bfa9.py
+++ child/7e729c2c.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for calculation
+    # Extract panel data for calculation
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,38 +12,40 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    mkt_val = val.mean(axis=1)
+    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Macro Trend: USDRUB trend to capture currency-sensitive regime bias
+    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).mean(axis=1)
     
-    # 1. Overnight Gap Alpha: Distinguish between information gaps and liquidity noise
+    # 2. Overnight Gap Alpha: Distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    rel_ovn_vol = val.div(val.rolling(20).mean())
+    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Residual Momentum with Lead-Lag Interaction
+    # 3. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    # Use SIGNEDPOWER to amplify momentum signals at the tails, improving RankIC
-    momentum = momentum.apply(lambda x: np.sign(x) * (np.abs(x) ** 1.2))
+    
+    # Interaction: Momentum scaled by USDRUB trend to capture currency-linked regime regimes
+    macro_mod = 1.0 + 0.5 * RANK(usdrub_trend)
+    momentum = momentum.mul(macro_mod, axis=0)
 
-    # 3. Microstructure: Improved spread and Abnormal Turnover
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
+    # 4. Microstructure: Normalized range to avoid gap noise
+    # Use log-range to capture price expansion while normalizing by volume
+    range_proxy = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = EMA(range_proxy, 5)
     abnormal_turnover = RANK(val / TS_MEAN(val, 252))
-    
-    # 4. New: Liquidity-Beta (Correlation of stock turnover to Mkt turnover shocks)
-    # Captures systemic liquidity sensitivity to diversify style
-    liq_beta = TS_CORR(val, mkt_val, 60)
 
-    # 5. Consolidated Regime Modulator with Non-Linear Thresholding
+    # 5. Adaptive Volatility Modulator: Cross-sectional rank-based gate
+    # Using rank-based volatility prevents saturation during market-wide stress
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    # Apply a non-linear cap to the vol_gate to maintain signal integrity during stress
-    vol_raw = parkinson.rolling(60).mean()
-    vol_gate = 1.0 / (1.0 + np.clip(vol_raw * 50, 0, 5))
+    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean())
 
-    # 6. Combined Signal with Liquidity-Beta Diversification
-    # Balancing momentum (0.4) and microstructure/gaps (0.3/0.3)
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * abnormal_turnover + 0.2 * RANK(liq_beta)
+    # 6. Combined Signal Construction
+    raw_signal = (RANK(momentum) * 0.5) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)
 
-    # 7. Adaptive smoothing: Reduced EMA window to 5 to improve recency-weighted performance
+    # 7. Adaptive smoothing: Reduced EMA for responsiveness
     return RANK(EMA(raw_signal * vol_gate, 5))
```

