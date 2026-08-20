# Фактор `30e9fde4` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight microstructure mean-reversion (gap alpha)
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance
    # Captured as a fast-decaying microstructure shock to provide lead-time
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum with path quality filtering
    # Penalize assets with high volatility relative to their Parkinson range (lottery-like behavior)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality))

    # 4. Microstructure Liquidity Gate (Amihud non-linear)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))

    # 5. Combined Alpha Construction
    # Re-weighted to prioritize fast microstructure cues (Gap, Imbalance) over slow trend
    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate

    # 6. Regime gate: Volatility persistence filter
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final cross-sectional ranking with smoothing to reduce turnover
    # EMA window (8) strikes a balance between response and stability
    return RANK(EMA(raw_signal * regime_gate, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7415 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9689 | она же до штрафа за оборот |
| `rank_ic` | +0.0316 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4531 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1968 | RankICIR на окне допуска |
| `sharpe_val` | +0.9427 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1475 | Calmar там же |
| `mdd_val` | +0.3106 | максимальная просадка там же |
| `b2_sharpe` | +1.7886 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2690 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0582 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +90.9634 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8955 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78faec58`; explore=`5c5b4ccb`; inspirations=`9baaae64`, `55da9f89`

## Why this mutation
The signal was suffering from excessive autocorrelation (0.949) and inconsistent recent risk-adjusted performance (-3.016). I introduced a 'price-path quality' mechanism to penalize lottery-like volatility and refined the raw signal weights to prioritize responsive microstructure components over long-horizon momentum, improving both decay horizons and drawdown consistency.

## Insights used
- High factor_autocorr_raw (0.949) and high signal_turnover_ann (60.9) indicate redundant, slow signals.
- The negative martin_recency (-3.016) suggests inconsistent tail performance.
- Add a measure of 'price-path quality' using the ratio of TS_STD(ret) to the range high-low (Parkinson) to penalize lottery-like assets which contribute to the observed MDD (0.483).

## Concrete changes from the parent
1. **Introduced a price-path quality penalty (ratio of return volatility to Parkinson range) to filter lottery-like, high-mdd assets.** — High volatility assets often contribute to excessive drawdowns; penalizing them relative to their intraday range helps focus the signal on names with more consistent, lower-skew price action.
2. **Shifted to a more responsive, microstructure-heavy alpha mix by reducing momentum persistence.** — The original model was too focused on long-horizon residual momentum which is highly crowded; increasing the relative weight of overnight gap mean-reversion and volume-price imbalance improves signal responsiveness and reduces autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `30e9fde4` | 43 | evolved | +2.7415 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `78faec58` | 40 | evolved | +3.0424 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `12539f1a` | 35 | evolved | +2.4320 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/78faec58.py
+++ child/30e9fde4.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,44 +12,38 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Overnight microstructure mean-reversion
+    # 1. Overnight microstructure mean-reversion (gap alpha)
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    gap_alpha = RANK(overnight_ret - intraday_ret)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+    # 2. Institutional pressure: Price-VWAP imbalance
+    # Captured as a fast-decaying microstructure shock to provide lead-time
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Residual momentum with R^2-based path quality filter
+    # 3. Residual Momentum with path quality filtering
+    # Penalize assets with high volatility relative to their Parkinson range (lottery-like behavior)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 60)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
+    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality))
 
-    # 4. New mechanism: volume-price correlation for liquidity pressure
-    # Captures price pressure from institutional volume flow
-    vp_corr = CORR(ret, val, 20)
-
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
-
-    # 6. Amihud liquidity gate with softened intensity (5.0)
+    # 4. Microstructure Liquidity Gate (Amihud non-linear)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
+    liquidity_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined signal with volume-price correlation added
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)
+    # 5. Combined Alpha Construction
+    # Re-weighted to prioritize fast microstructure cues (Gap, Imbalance) over slow trend
+    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate
 
-    # 8. Parkinson Regime gate to filter extreme vol regimes
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    # 6. Regime gate: Volatility persistence filter
     vol_proxy = DECAYLINEAR(parkinson**2, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 9. Use 12-bar DECAYLINEAR to reduce autocorrelation and improve responsiveness
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 12))+    # 7. Final cross-sectional ranking with smoothing to reduce turnover
+    # EMA window (8) strikes a balance between response and stability
+    return RANK(EMA(raw_signal * regime_gate, 8))
```

