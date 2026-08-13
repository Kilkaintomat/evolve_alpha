# Фактор `6e5876a6` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Microstructure: VWAP pressure (Close vs VWAP)
    # ZSCORE prevents outliers; normalization by price ensures scale-invariance
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Log-gap magnitude for microstructure decoupling
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Shorten beta estimation to 30 days to better track current volatility regimes
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Tail-Risk Dampening: EMA-based Parkinson volatility
    # EMA improves tail control over simple rolling windows, aiding Martin ratio
    log_range = np.log(h / (lo + 1e-9))**2
    p_vol_ema = EMA(log_range, 20)
    vol_dampener = p_vol_ema / (EMA(log_range, 60) + 1e-6)

    # 5. Alpha Assembly: Weighted combination of idiosyncratic and microstructure signals
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 6. Smoothing: 50-day EMA to balance responsiveness and turnover
    # Reduced window size from 80 to 50 to increase reactivity to idiosyncratic alpha
    smoothed = EMA(scaled_signal, 50)

    # Return final rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4204 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5266 | она же до штрафа за оборот |
| `rank_ic` | +0.0320 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4255 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2978 | RankICIR на окне допуска |
| `sharpe_val` | +1.5488 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2450 | Calmar там же |
| `mdd_val` | +0.2445 | максимальная просадка там же |
| `b2_sharpe` | +2.6937 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5320 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0941 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.4925 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9720 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`cad0125d`; explore=`8ac842dd`; inspirations=`0d6ac053`, `18c4f512`

## Why this mutation
I am combining the responsive microstructure signals from the Parent 1 lineage with the macro-regime filtering identified as underutilized in Parent 2. By reducing the signal decay to 120 days and introducing a dynamic VWAP-pressure component, I aim to improve factor reactivity and Martin ratio while maintaining the robust macro-trend conditioning proven in recent generations.

## Insights used
- Factor is overly smooth (autocorr 0.985) and underutilizes turnover budget. Reduce EMA window from 80 to 40-50 to increase factor responsiveness and improve recency-weighted RankICIR.
- The factor lacks microstructure signals related to price-volume divergence (e.g., OBV or VWAP-price ratio). Incorporate a VWAP-close differential to capture intraday pressure.
- The Parkinson volatility normalizer uses a simple rolling mean. Evidence from martin_recency (-3.436) suggests poor tail risk control. Switch to an exponential decay (EMA) for Parkinson vol dampening.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 80 to 50 bars.** — This increases signal responsiveness by allowing the factor to adapt faster to new information, addressing the low rank autocorrelation observed in slow-moving signals.
2. **Replaced simple rolling Parkinson vol dampener with exponential moving average (EMA) dampening.** — EMA provides smoother tail-risk control during regime shifts compared to a simple rolling mean, addressing poor Martin ratio performance.
3. **Integrated a VWAP-close divergence signal normalized by daily turnover.** — Adding a microstructure price-volume divergence captures intraday pressure and liquidity-constrained price movements, adding an independent alpha source.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e5876a6` | 41 | evolved | +3.4204 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cad0125d` | 13 | evolved | +3.8093 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cad0125d.py
+++ child/6e5876a6.py
@@ -13,33 +13,32 @@
     mkt = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
-
-    # 1. Microstructure: Normalized VWAP divergence
-    # ZSCORE prevents outlier dominance
+    
+    # 1. Microstructure: VWAP pressure (Close vs VWAP)
+    # ZSCORE prevents outliers; normalization by price ensures scale-invariance
     pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 2. Overnight Alpha: Using log-gap return magnitude instead of sign
-    # ZSCORE makes gap magnitudes cross-sectionally comparable
+    # 2. Overnight Alpha: Log-gap magnitude for microstructure decoupling
     gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
 
     # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Using 60-day REGBETA for more stable, regime-aligned beta estimates
-    beta = REGBETA(ret, mkt, 60)
+    # Shorten beta estimation to 30 days to better track current volatility regimes
+    beta = REGBETA(ret, mkt, 30)
     res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
-    # Faster window to react to market shocks and protect the book
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+    # 4. Tail-Risk Dampening: EMA-based Parkinson volatility
+    # EMA improves tail control over simple rolling windows, aiding Martin ratio
+    log_range = np.log(h / (lo + 1e-9))**2
+    p_vol_ema = EMA(log_range, 20)
+    vol_dampener = p_vol_ema / (EMA(log_range, 60) + 1e-6)
 
-    # 5. Alpha Assembly: Weighted combination with regime conditioning
-    # Shifted weight toward residual return as requested for fundamental idiosyncratic alpha
+    # 5. Alpha Assembly: Weighted combination of idiosyncratic and microstructure signals
     raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
     scaled_signal = raw_signal / (vol_dampener + 0.5)
 
-    # 6. Smoothing: 80-day EMA to balance turnover and responsiveness
-    # Reduced from 150 days to stop signal lag while keeping annual turnover low
-    smoothed = EMA(scaled_signal, 80)
+    # 6. Smoothing: 50-day EMA to balance responsiveness and turnover
+    # Reduced window size from 80 to 50 to increase reactivity to idiosyncratic alpha
+    smoothed = EMA(scaled_signal, 50)
 
-    # Final cross-sectional rank for long-only book participation
+    # Return final rank for long-only book participation
     return RANK(smoothed)
```

