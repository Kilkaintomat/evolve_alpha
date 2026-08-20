# Фактор `0a4506fe` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Gap: Capture news sentiment occurring outside trading hours
    gap = (open_price / close.shift(1)) - 1.0
    
    # 2. Microstructure: VWAP divergence (126-bar decay for trend-based mean reversion)
    vwap_div = DECAYLINEAR((close / (vwap + 1e-6)) - 1.0, 126)
    
    # 3. Residual Momentum: Idiosyncratic skill using 126-day beta for long-term consistency
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)
    
    # 4. Volatility Scaling: Use log-transformation of residual volatility to damp signal noise
    # Log-scaling prevents specific assets from dominating the factor due to low-volatility bias
    vol_of_vol = TS_STD(resid_ret, 60)
    vol_damp = 1.0 / (np.log1p(vol_of_vol) + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum, gap, and mean-reversion components
    # Weights are chosen to balance momentum persistence with gap-based news and VWAP reversion
    raw_signal = (momentum + 0.3 * gap - 0.4 * vwap_div) * vol_damp
    
    # 6. Cross-sectional ranking using ZSCORE
    # Apply final smoothing with a 5-bar decay to ensure low turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 5)
    
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8316 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0122 | она же до штрафа за оборот |
| `rank_ic` | +0.0245 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3378 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0015 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2378 | RankICIR на окне допуска |
| `sharpe_val` | +1.4912 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0422 | Calmar там же |
| `mdd_val` | +0.2716 | максимальная просадка там же |
| `b2_sharpe` | +3.1536 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6317 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0614 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.2519 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9236 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9611 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b00463ca`; explore=`6ce48835`; inspirations=`9377f032`, `e0bb385b`

## Why this mutation
The current factor suffers from high turnover and noise. I am incorporating an overnight gap signal and replacing linear volatility dampening with a non-linear, robust approach; these changes leverage the identified beneficial insights to stabilize the signal and reduce churn.

## Insights used
- High signal turnover (265.5) significantly penalizes fitness. The current factor uses daily ZSCORE, causing excessive rebalancing. Shift to a slower, decay-smoothed logic to lower turnover below 50.
- The factor lacks overnight-gap information. Incorporate (open / close.shift(1) - 1) as a separate signal component to distinguish between overnight news sentiment and intraday volume-weighted price discovery.
- The volatility dampening (1 / vol_of_vol) is linear, forcing extreme weights on low-vol stocks. Use a non-linear decay or log-transform of the vol_of_vol to prevent single-stock dominance in rank.

## Concrete changes from the parent
1. **Integrated overnight gap (Open/Close_t-1 - 1) as a distinct alpha component to isolate gap-based news signals.** — Separating overnight information from intraday VWAP divergence allows for a more granular Alpha signal, which is known to be a structural source of alpha separate from intraday price discovery.
2. **Replaced linear volatility scaling with a non-linear log-transformed inverse volatility filter.** — Linear inverse volatility dampening disproportionately weights low-volatility names; log-transformation ensures that the signal weights remain robust to extremes in the cross-section, reducing churn.
3. **Extended decay windows to 126 bars and switched to non-linear signal aggregation to lower turnover.** — Aggressive 126-day windows smooth the signal significantly, reducing the reliance on noisy daily ZSCORE and lowering the annual turnover penalty, which directly addresses the high turnover fitness drag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0a4506fe` | 14 | evolved | +1.8316 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b00463ca` | 10 | evolved | +1.3810 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b00463ca.py
+++ child/0a4506fe.py
@@ -4,43 +4,36 @@
 from helper import DECAYLINEAR, RANK, REGBETA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract panel data and unstack for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
     
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    # Divergence from VWAP is a classic mean-reversion proxy
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    # 1. Overnight Gap: Capture news sentiment occurring outside trading hours
+    gap = (open_price / close.shift(1)) - 1.0
     
-    # 2. Amihud Illiquidity: Measure of market impact cost (abs_ret / value_turnover)
-    # Lower Amihud denotes higher liquidity; we rank this to prioritize tradeable, stable names
-    amihud = (ret.abs()) / (val + 1e-6)
-    liq_rank = RANK(amihud)
+    # 2. Microstructure: VWAP divergence (126-bar decay for trend-based mean reversion)
+    vwap_div = DECAYLINEAR((close / (vwap + 1e-6)) - 1.0, 126)
     
-    # 3. Residual Momentum: Isolate idiosyncratic skill using 60-day beta
-    # Decay-smoothed to reduce sensitivity to spurious daily returns
-    beta = REGBETA(ret, mkt, 60)
+    # 3. Residual Momentum: Idiosyncratic skill using 126-day beta for long-term consistency
+    beta = REGBETA(ret, mkt, 126)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 45)
+    momentum = DECAYLINEAR(resid_ret, 126)
     
-    # 4. Volatility-of-Volatility: Dynamic scaling to identify trend-breaking regimes
-    # We use the volatility of the residual return to dampen signals in unstable regimes
-    vol_of_vol = TS_STD(resid_ret, 20)
-    vol_damp = 1.0 / (vol_of_vol + 1e-6)
+    # 4. Volatility Scaling: Use log-transformation of residual volatility to damp signal noise
+    # Log-scaling prevents specific assets from dominating the factor due to low-volatility bias
+    vol_of_vol = TS_STD(resid_ret, 60)
+    vol_damp = 1.0 / (np.log1p(vol_of_vol) + 1e-6)
     
-    # 5. Integrate signals: Combine mean-reversion, momentum, and liquidity
-    # Balancing momentum persistence with institutional mean-reversion
-    raw_signal = (momentum - 0.5 * vwap_div) * vol_damp
+    # 5. Composite Alpha Construction
+    # Combine momentum, gap, and mean-reversion components
+    # Weights are chosen to balance momentum persistence with gap-based news and VWAP reversion
+    raw_signal = (momentum + 0.3 * gap - 0.4 * vwap_div) * vol_damp
     
-    # 6. Apply liquidity-based coverage constraint
-    # Relaxing the filter to 0.3 quantile to broaden the universe while keeping liquid names
-    liq_mask = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
-    final_signal = raw_signal * liq_rank * liq_mask
+    # 6. Cross-sectional ranking using ZSCORE
+    # Apply final smoothing with a 5-bar decay to ensure low turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 5)
     
-    # 7. Final cross-sectional ranking
-    # Using ZSCORE for better spread across the 50-name cross-section
-    return ZSCORE(final_signal)+    return ZSCORE(smoothed_signal)
```

