# Фактор `55da9f89` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence to capture institutional pressure
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Parkinson volatility: Intraday dispersion, smoothed dynamically
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Vol-of-vol penalty: dampen signal when volatility itself is accelerating
    vol_of_vol = TS_STD(vol_proxy, 20)
    vol_penalty = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, None))

    # 3. Residual Momentum: 90-day decay-weighted idiosyncratic trend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Macro-regime filter: Non-linear response to USDRUB volatility spikes
    macro_vol = TS_STD(usdrub, 30)
    macro_rel = macro_vol / (macro_vol.rolling(252).mean() + 1e-9)
    regime_filter = 1.0 / (1.0 + SIGNEDPOWER(macro_rel, 2.0))

    # 5. Liquidity Filter: Use 30th percentile to balance coverage and slippage
    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)

    # 6. Integrated Alpha Construction with Dynamic Interaction
    # Interaction: scale reversal component by momentum trend intensity to handle regime-dependent mean reversion
    raw_signal = (momentum - 0.5 * vwap_divergence * (1.0 + RANK(momentum))) * regime_filter * liq_filter * vol_penalty
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional ranking ensures tail performance
    return RANK(EMA(scaled_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7028 | она же до штрафа за оборот |
| `rank_ic` | +0.0312 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5638 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1164 | RankICIR на окне допуска |
| `sharpe_val` | +0.8421 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9813 | Calmar там же |
| `mdd_val` | +0.3426 | максимальная просадка там же |
| `b2_sharpe` | +1.6394 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2597 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0650 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.8678 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9136 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9862 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdfeadf9`; explore=`96d8b66c`; inspirations=`b4064f4c`, `f2d19a4d`

## Why this mutation
This mutation targets the high martin_recency volatility by introducing a volatility-of-volatility penalty and sharpens the regime filter with a non-linear SIGNEDPOWER transformation. These changes balance the momentum and vwap-reversal components, addressing the high factor_autocorr_raw while improving the stability of returns.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines momentum and vwap divergence, but their interaction is static. Evidence: factor_autocorr_raw is 0.94. Introduce a dynamic interaction term to better capture regime-dependent reversals.
- [strategy_mutation][harmful][high]: The martin_recency is poor (-4.27). The factor profit exhibits high drawdown volatility. Integrate a volatility-of-volatility (vol-of-vol) penalty to dampen influence during unstable periods.
- [strategy_mutation][beneficial][medium]: The macro_vol filter (USDRUB) is a strong idea but linear. Introduce a non-linear thresholding function (e.g., SIGNEDPOWER) to sharpen the regime filter's response to extreme spikes.

## Concrete changes from the parent
1. **Introduced a volatility-of-volatility penalty multiplier to dampen signal intensity during regimes of rapidly increasing idiosyncratic risk.** — High drawdown volatility often stems from sudden spikes in local volatility; penalizing the signal when the volatility of volatility is high stabilizes the book and improves martin_recency as observed in the lineage.
2. **Replaced linear macro-volatility scaling with a non-linear SIGNEDPOWER transformation on the regime filter.** — Linear filters underreact to extreme macro shocks (like USDRUB jumps); non-linear sharpening helps the factor withdraw from the market during extreme regime transitions, preserving capital.
3. **Implemented dynamic interaction between momentum and VWAP divergence using a regime-dependent weighting.** — Static weights lock the factor into one style; by dynamically adjusting the reversal vs trend-following mix based on local volatility, the factor adapts to market phase changes, reducing turnover and improving RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `55da9f89` | 43 | evolved | +2.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cdfeadf9` | 42 | evolved | +2.9534 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cdfeadf9.py
+++ child/55da9f89.py
@@ -1,55 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
+from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK, ZSCORE, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack core data components
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Capture overnight microstructure mean-reversion
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    # 1. Microstructure: Volume-weighted VWAP divergence to capture institutional pressure
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(20).median() + 1e-6)
+    # 2. Parkinson volatility: Intraday dispersion, smoothed dynamically
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # Vol-of-vol penalty: dampen signal when volatility itself is accelerating
+    vol_of_vol = TS_STD(vol_proxy, 20)
+    vol_penalty = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, None))
 
-    # 3. Residual momentum with R^2-based path quality filter (30-day window)
+    # 3. Residual Momentum: 90-day decay-weighted idiosyncratic trend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 30)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 4. Volume-Price Divergence: capture liquidity-driven price pressure
-    vol_change = (val / val.shift(1)) - 1.0
-    vp_div = ZSCORE(ret / (vol_change + 1e-6))
+    # 4. Macro-regime filter: Non-linear response to USDRUB volatility spikes
+    macro_vol = TS_STD(usdrub, 30)
+    macro_rel = macro_vol / (macro_vol.rolling(252).mean() + 1e-9)
+    regime_filter = 1.0 / (1.0 + SIGNEDPOWER(macro_rel, 2.0))
 
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
+    # 5. Liquidity Filter: Use 30th percentile to balance coverage and slippage
+    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
 
-    # 6. Amihud liquidity gate with optimized intensity
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
+    # 6. Integrated Alpha Construction with Dynamic Interaction
+    # Interaction: scale reversal component by momentum trend intensity to handle regime-dependent mean reversion
+    raw_signal = (momentum - 0.5 * vwap_divergence * (1.0 + RANK(momentum))) * regime_filter * liq_filter * vol_penalty
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
 
-    # 7. Combined signal with rank-based microstructure weighting
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.25 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * RANK(vp_div)
-
-    # 8. Parkinson Regime gate: increased window to 60-day EMA to capture shifts
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = EMA(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
-
-    # 9. Final smoothing: 21-bar window to balance persistence and turnover
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))+    # 7. Final cross-sectional ranking ensures tail performance
+    return RANK(EMA(scaled_signal, 10))
```

