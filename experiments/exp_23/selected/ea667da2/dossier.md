# Фактор `ea667da2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Microstructure cost proxy
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Volume-Price Divergence: ZSCORE of (Return / Vol Change) to capture accumulation/distribution
    vol_change = (val / val.shift(1)) - 1.0
    vp_div = ZSCORE(ret / (vol_change + 1e-6))

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Amihud liquidity gate with softened intensity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 7. Combined signal
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_div)

    # 8. Parkinson Regime gate with volatility persistence (EMA of squared range)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(parkinson**2, 20)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 9. Use 8-bar DECAYLINEAR to improve responsiveness to alpha decay
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0844 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2771 | она же до штрафа за оборот |
| `rank_ic` | +0.0343 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6379 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1879 | RankICIR на окне допуска |
| `sharpe_val` | +0.7195 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3672 | Calmar там же |
| `mdd_val` | +0.2140 | максимальная просадка там же |
| `b2_sharpe` | +0.1717 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0191 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0139 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +77.1001 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8910 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8420 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7163e5d4`; explore=`78faec58`; inspirations=`f018ed6f`, `f66f2c59`

## Why this mutation
I am introducing a dynamic volume-price divergence mechanism to replace the static correlation and applying a adaptive GARCH-like volatility persistent gate to filter regime shifts. This preserves the high-performing residual momentum core while directly addressing the identified rigidities and high autocorrelation in volatility-gated signal components.

## Insights used
- Factor autocorrelation is 0.941, indicating excessive stability. The signal is too slow, causing poor adaptation to recent market regime shifts. Reduce DECAYLINEAR period from 12 or replace with shorter-term responsive components.
- Introduce a new 'volume-price divergence' mechanism by comparing the change in volume relative to price returns. This captures institutional accumulation/distribution patterns better than simple vp_corr.
- The Parkinson regime gate (regime_gate) filters extreme vol regimes but does not account for volatility clustering. Incorporate a GARCH-like persistence measure to improve the filtering of high-volatility regimes.

## Concrete changes from the parent
1. **Replaced static CORR(ret, val, 20) with a dynamic volume-price divergence signal measured as the ZSCORE of the ratio of price return to volume change.** — Simple correlation often fails to capture the 'divergence' characteristic of institutional accumulation/distribution. ZSCORING the price-to-volume ratio creates a cross-sectionally comparable measure of relative intensity.
2. **Replaced static Parkinson regime gate with a persistence-aware volatility gate by smoothing the volatility proxy with an exponential weighted moving average (EMA) of the squared Parkinson range.** — Volatility clusters; a simple DECAYLINEAR filter reacts to spikes but fails to identify persistent high-volatility regimes. EMA smoothing captures the 'memory' of the current volatility environment, preventing over-trading during transition phases.
3. **Reduced final signal smoothing window from 12 to 8 bars.** — Lowering the decay window improves responsiveness to short-term alpha signals as highlighted by the high autocorrelation observed in the parent program.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ea667da2` | 41 | evolved | +3.0844 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7163e5d4` | 10 | evolved | +2.7679 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5f69cdb7` | 4 | evolved | +1.0894 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4bfed465` | 1 | seed | +1.0438 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7163e5d4.py
+++ child/ea667da2.py
@@ -1,44 +1,55 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, DELTA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-regime filter: USDRUB 20-day trend captures FX sensitivity
-    # This helps differentiate the signal from pure equity-momentum factors
-    fx_trend = DELTA(usdrub, 20)
-    
-    # 2. Distance to rolling 252-day high (trend exhaustion proxy)
-    roll_max = TS_MAX(high, 252)
-    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)
+    # 1. Overnight microstructure mean-reversion
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Intraday gap reversal: captures overnight mean reversion
-    gap_signal = -1.0 * ((open_p / close.shift(1)) - 1)
+    # 2. Microstructure cost proxy
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 4. Volatility damping via Parkinson range (10-day window for responsiveness)
-    parkinson = (TS_MAX(high, 10) / (TS_MIN(low, 10) + 1e-9))
-    vol_damp = 1.0 / (parkinson + 0.1)
+    # 3. Residual momentum with R^2-based path quality filter
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum_base = DECAYLINEAR(resid_ret, 60)
+    trend_quality = RSQUARE_T(resid_ret, 60)
+    momentum = momentum_base * RANK(trend_quality)
 
-    # 5. Amihud Liquidity Factor: target liquidity friction to avoid noise
-    amihud = abs(ret) / (value + 1e-6)
-    liq_factor = RANK(amihud)
+    # 4. Volume-Price Divergence: ZSCORE of (Return / Vol Change) to capture accumulation/distribution
+    vol_change = (val / val.shift(1)) - 1.0
+    vp_div = ZSCORE(ret / (vol_change + 1e-6))
 
-    # 6. Combined Signal with macro-filter interaction
-    # Non-linear interaction targets regime-specific momentum
-    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor * RANK(fx_trend)
+    # 5. Macro-regime adjustment for FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 7. Optimized smoothing: reduced to 15 to boost decay and responsiveness
-    final_signal = DECAYLINEAR(raw_signal, 15)
+    # 6. Amihud liquidity gate with softened intensity
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
 
-    # 8. Final cross-sectional ranking
-    return RANK(final_signal)+    # 7. Combined signal
+    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_div)
+
+    # 8. Parkinson Regime gate with volatility persistence (EMA of squared range)
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_proxy = EMA(parkinson**2, 20)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 9. Use 8-bar DECAYLINEAR to improve responsiveness to alpha decay
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 8))
```

