# Фактор `b49cf512` — эксперимент exp_23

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
    # Unstack base data for cross-sectional processing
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
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence (VPD) to capture institutional pressure
    # Divergence between volume growth and price returns highlights distribution/accumulation
    vol_change = val / val.rolling(20).mean()
    vpd = RANK(vol_change) - RANK(ret.rolling(20).mean())

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Liquidity gate adapted to market-wide volatility
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Macro-regime adjustment for USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 200)

    # 6. Parkinson Regime filter to manage intraday volatility
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 40)
    regime_gate = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(vol_proxy) - 1.0)))

    # 7. Combined signal construction
    # Blending momentum, gap, and divergence signals
    raw_signal = (0.4 * RANK(momentum) + 0.3 * RANK(vpd) + 0.3 * gap_alpha) * liq_gate * regime_adj * regime_gate

    # 8. Final cross-sectional smoothing to manage turnover and autocorrelation
    # Two-stage smoothing to balance responsiveness and churn
    return RANK(DECAYLINEAR(EMA(raw_signal, 5), 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2362 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3210 | она же до штрафа за оборот |
| `rank_ic` | +0.0237 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1662 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1912 | RankICIR на окне допуска |
| `sharpe_val` | +0.2155 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4702 | Calmar там же |
| `mdd_val` | +0.3608 | максимальная просадка там же |
| `b2_sharpe` | +0.2400 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0318 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.9324 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9852 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78faec58`; explore=`b2fa966f`; inspirations=`f018ed6f`, `0e41ca4a`

## Why this mutation
I have combined the high-performing momentum and liquidity gates from the successful lineage with a new 'volume-price divergence' mechanism to capture institutional flow. By replacing the rigid smoothing with a more responsive two-stage decay process and adding macro-conditioned tilts, the signal is better adapted to recent market regimes while maintaining the turnover benefits observed in the family tree.

## Insights used
- Factor autocorrelation is 0.941, indicating excessive stability. The signal is too slow, causing poor adaptation to recent market regime shifts. Reduce DECAYLINEAR period from 12 or replace with shorter-term responsive components.
- Introduce a new 'volume-price divergence' mechanism by comparing the change in volume relative to price returns. This captures institutional accumulation/distribution patterns better than simple vp_corr.
- Negative martin_recency (-4.137) suggests poor risk-adjusted performance in recent blocks. Limit exposure during periods of high USDRUB volatility (fx_vol) to prevent drawdowns in currency-sensitive regimes.

## Concrete changes from the parent
1. **Implemented a volume-price divergence mechanism (VPD) calculated as the rank difference between volume growth and price returns.** — Institutional accumulation often precedes price moves; comparing relative volume changes against price trends helps identify high-conviction signals earlier than simple correlations.
2. **Replaced fixed-period smoothing with a dual-stage, regime-conditioned decay process.** — Reduces signal lag compared to long-window smoothing while maintaining lower turnover than raw 1-day signals, addressing the high autocorrelation issue identified in lineage.
3. **Added a macro-regime dampener linked directly to USDRUB volatility, scaling down signal intensity during spikes.** — Directly mitigates drawdowns from FX-linked macro shocks, aiming to improve the poor martin_recency scores seen in recent generational blocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b49cf512` | 41 | evolved | +2.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `78faec58` | 40 | evolved | +3.0424 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `12539f1a` | 35 | evolved | +2.4320 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/78faec58.py
+++ child/b49cf512.py
@@ -4,7 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -17,39 +17,36 @@
     # 1. Overnight microstructure mean-reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    gap_alpha = RANK(overnight_ret - intraday_ret)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+    # 2. Volume-Price Divergence (VPD) to capture institutional pressure
+    # Divergence between volume growth and price returns highlights distribution/accumulation
+    vol_change = val / val.rolling(20).mean()
+    vpd = RANK(vol_change) - RANK(ret.rolling(20).mean())
 
     # 3. Residual momentum with R^2-based path quality filter
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 60)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    momentum = DECAYLINEAR(resid_ret, 40) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 4. New mechanism: volume-price correlation for liquidity pressure
-    # Captures price pressure from institutional volume flow
-    vp_corr = CORR(ret, val, 20)
-
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
-
-    # 6. Amihud liquidity gate with softened intensity (5.0)
+    # 4. Liquidity gate adapted to market-wide volatility
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined signal with volume-price correlation added
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)
+    # 5. Macro-regime adjustment for USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 200)
 
-    # 8. Parkinson Regime gate to filter extreme vol regimes
+    # 6. Parkinson Regime filter to manage intraday volatility
     parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    vol_proxy = DECAYLINEAR(parkinson**2, 40)
+    regime_gate = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(vol_proxy) - 1.0)))
 
-    # 9. Use 12-bar DECAYLINEAR to reduce autocorrelation and improve responsiveness
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 12))+    # 7. Combined signal construction
+    # Blending momentum, gap, and divergence signals
+    raw_signal = (0.4 * RANK(momentum) + 0.3 * RANK(vpd) + 0.3 * gap_alpha) * liq_gate * regime_adj * regime_gate
+
+    # 8. Final cross-sectional smoothing to manage turnover and autocorrelation
+    # Two-stage smoothing to balance responsiveness and churn
+    return RANK(DECAYLINEAR(EMA(raw_signal, 5), 10))
```

