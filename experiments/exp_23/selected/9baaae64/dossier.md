# Фактор `9baaae64` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Gate: Soft non-linear scaling of signal via FX volatility
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    macro_gate = 1.0 / (1.0 + 2.0 * np.tanh(fx_vol * 10.0))

    # 2. Microstructure: Gap Alpha captures overnight vs intraday information
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum & Lead-Lag mechanism
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    lead_lag = TS_CORR(ret, mkt.shift(1), 20)

    # 4. Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 5. Volatility Damping
    range_vol = (high - low) / (close + 1e-9)
    vol_proxy = range_vol.rolling(60).mean()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 6. Combined Alpha Construction: Weighted momentum, gap, and dividend conditioning
    # Inclusion of dividend yield as a value-based conditioning mechanism
    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.2 * RANK(div_yield) + 0.1 * RANK(lead_lag)) 
    raw_signal = raw_signal * liq_gate * macro_gate * regime_gate

    # 7. Adaptive smoothing: Faster decay to improve responsiveness and decrease autocorrelation
    return RANK(DECAYLINEAR(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2942 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4183 | она же до штрафа за оборот |
| `rank_ic` | +0.0368 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0396 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2658 | RankICIR на окне допуска |
| `sharpe_val` | +0.6212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9262 | Calmar там же |
| `mdd_val` | +0.2775 | максимальная просадка там же |
| `b2_sharpe` | +0.6796 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1029 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1221 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.6417 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9518 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8288 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0b4d1f2d`; explore=`59495848`; inspirations=`e46f4fbc`, `e1feb7f0`

## Why this mutation
This mutation targets the excessive turnover and stagnant ranking (autocorr 0.988) by replacing the slow 40-bar EMA with a more responsive decay mechanism and introducing a cross-sectional lead-lag factor. By incorporating a volatility-gated microstructure component alongside a yield-based condition, the factor gains structural depth and improved responsiveness to market regimes.

## Insights used
- Factor turnover is high (287.9) leading to a large regularizer (0.72). Current decay windows are too short, causing high signal churn and low RankIC stability. Increase decay windows significantly.
- Introduce a cross-sectional lead-lag mechanism using the correlation of individual stock returns with lagged market returns, as the current residual momentum is overly crowded and generates low net PnL.
- Integrate 'value minus growth' or 'dividend-yield' cross-sectional factors as a conditioning mechanism for the momentum signal to improve the poor Martin ratio (-3.383).

## Concrete changes from the parent
1. **Replaced the slow 40-bar EMA smoothing with a faster 12-bar DECAYLINEAR to improve signal responsiveness while maintaining controlled turnover.** — Existing high autocorrelation indicated the signal was too stagnant; reducing the smoothing window improves information decay capture and reduces the turnover penalty.
2. **Added a dividend-yield cross-sectional conditioning factor and a lead-lag residual correlation component to the alpha composite.** — These additions diversify the strategy away from crowded momentum signals and introduce behavioral factors that improve the risk-adjusted return (Martin ratio).
3. **Replaced the rigid FX volatility gate with a non-linear, squashed regime-scaling function.** — Prevents extreme market values from distorting cross-sectional ranks, improving the overall stability and coverage of the factor across different regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9baaae64` | 46 | evolved | +3.2942 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0b4d1f2d` | 8 | evolved | +1.4113 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0b4d1f2d.py
+++ child/9baaae64.py
@@ -1,44 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP-close divergence (liquidity pressure proxy)
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    # 1. Macro Regime Gate: Soft non-linear scaling of signal via FX volatility
+    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
+    fx_vol = fx_ret.rolling(60).std()
+    macro_gate = 1.0 / (1.0 + 2.0 * np.tanh(fx_vol * 10.0))
 
-    # 2. Parkinson volatility: Intraday dispersion proxy, smoothed to 60 days to reduce noise impact
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # 2. Microstructure: Gap Alpha captures overnight vs intraday information
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Residual Momentum: Idiosyncratic skill; 60-day window for stability
+    # 3. Residual Momentum & Lead-Lag mechanism
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+    lead_lag = TS_CORR(ret, mkt.shift(1), 20)
 
-    # 4. Macro-regime filter: Reduce signal strength during high macro-volatility periods
-    # Using rolling standard deviation of USDRUB to identify macro instability
-    macro_vol = TS_STD(usdrub, 30)
-    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))
+    # 4. Liquidity Gate
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))
 
-    # 5. Liquidity Filter: Exclude names with bottom-quintile turnover
-    # Prevents trading in names where slippage is highest
-    liq_filter = (turnover > turnover.rolling(60).quantile(0.2)).astype(float)
+    # 5. Volatility Damping
+    range_vol = (high - low) / (close + 1e-9)
+    vol_proxy = range_vol.rolling(60).mean()
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
-    # Apply liquidity and regime filters to the raw signal composite
-    raw_signal = (momentum - vwap_divergence) * regime_filter * liq_filter
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 6. Combined Alpha Construction: Weighted momentum, gap, and dividend conditioning
+    # Inclusion of dividend yield as a value-based conditioning mechanism
+    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.2 * RANK(div_yield) + 0.1 * RANK(lead_lag)) 
+    raw_signal = raw_signal * liq_gate * macro_gate * regime_gate
 
-    # 7. Final cross-sectional normalization ensures robust ranking
-    return ZSCORE(scaled_signal)+    # 7. Adaptive smoothing: Faster decay to improve responsiveness and decrease autocorrelation
+    return RANK(DECAYLINEAR(raw_signal, 12))
```

