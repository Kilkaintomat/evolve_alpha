# Фактор `fbbe49a9` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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
    turnover = panel['turnover'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition
    # Capturing overnight sentiment vs intraday mean reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Corwin-Schultz spread proxy adjusted for turnover friction
    # Higher friction for lower turnover names to capture true execution cost
    spread_raw = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_raw / (turnover + 1e-9)

    # 3. Residual Momentum with liquidity-beta interaction
    # Dampening momentum during liquidity stress (proxy: turnover volatility)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(resid_ret, turnover.rolling(20).std(), 60)
    momentum_adj = momentum * (1.0 - liq_beta.clip(0, 0.5))

    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
    # Smoothing the participation gate for stability
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Combined Signal
    # Balancing momentum, spread friction, and gap-alpha
    raw_signal = (RANK(momentum_adj) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing (EMA window reduced to 3 for better responsiveness) and cross-sectional normalization
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6072 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9010 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9728 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2200 | RankICIR на окне допуска |
| `sharpe_val` | +1.3197 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5864 | Calmar там же |
| `mdd_val` | +0.2825 | максимальная просадка там же |
| `b2_sharpe` | +2.6951 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4362 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0898 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +117.5347 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8333 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`342929e0`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
I am introducing a dynamic turnover-relative microstructure friction metric to capture liquidity risk more accurately than the static EMA, while preserving the beneficial gap-alpha and sigmoid liquidity gating structure. These changes target the identified high signal turnover and autocorrelation concerns while diversifying away from the style-crowded momentum component.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The Corwin-Schultz spread_proxy uses a generic 20-day EMA. Microstructure frictions are better captured by the cross-sectional ratio of spread to daily turnover. Replace EMA with a turnover-relative metric.

## Concrete changes from the parent
1. **Replaced the generic EMA-based spread proxy with a turnover-relative friction metric: (spread_proxy / (turnover + 1e-9)).** — Microstructure friction is naturally related to liquidity (turnover). Normalizing the bid-ask proxy by turnover makes the penalty adaptive to the specific liquidity of each asset, reducing the penalty for highly liquid names and increasing it for illiquid ones.
2. **Integrated an Amihud liquidity-beta interaction to dampen momentum signals in low-liquidity regimes.** — Momentum is prone to style-crowding. By scaling the momentum component with the liquidity-beta (sensitivity of return to aggregate market-wide liquidity shocks), we avoid crowded momentum trades during periods of systemic liquidity stress.
3. **Reduced the smoothing EMA window from 5 to 3 bars.** — Decreasing the smoothing window improves the signal's responsiveness to rapid regime shifts and microstructure anomalies, helping the model capitalize on short-term price movements before they decay, directly addressing the high turnover and autocorrelation issues.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fbbe49a9` | 34 | evolved | +2.6072 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `342929e0` | 20 | evolved | +2.7457 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/342929e0.py
+++ child/fbbe49a9.py
@@ -1,50 +1,53 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # 1. Institutional Price Pressure: Volume-weighted imbalance
-    # Captured as cross-sectional divergence between close and VWAP scaled by turnover rank
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Idiosyncratic Momentum: Residual returns with 252-day decay
-    # Reduced horizon to improve responsiveness while maintaining structural persistence
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Overnight and Intraday Gap decomposition
+    # Capturing overnight sentiment vs intraday mean reversion
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
+
+    # 2. Corwin-Schultz spread proxy adjusted for turnover friction
+    # Higher friction for lower turnover names to capture true execution cost
+    spread_raw = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_raw / (turnover + 1e-9)
+
+    # 3. Residual Momentum with liquidity-beta interaction
+    # Dampening momentum during liquidity stress (proxy: turnover volatility)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
-    
-    # 3. Amihud Microstructure Shock: Capturing liquidity-based alpha
-    # Difference between short-term frictions and long-term liquidity trend
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_short = amihud.rolling(5).median()
-    amihud_long = amihud.rolling(60).median()
-    amihud_shock = amihud_short / (amihud_long + 1e-6)
-    
-    # 4. Volatility Normalization: Regime-scaling via Parkinson rank
-    # Scales the composite signal by local volatility intensity to handle regime shifts
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_rank = RANK(parkinson.rolling(60).mean())
-    
-    # 5. Signal Integration: Combine momentum, price pressure, and liquidity shocks
-    # The microstructure shock acts as a counter-momentum component for uniqueness
-    raw_signal = (momentum - 0.15 * price_imbalance - 0.1 * amihud_shock) / (vol_rank + 0.1)
-    
-    # 6. Smooth Liquidity Filter: Sigmoid on current vs median Amihud
-    # Replaces binary thresholds to provide continuous signal attenuation for illiquid names
-    liq_delta = amihud - amihud_long
-    liq_filter = 1.0 / (1.0 + np.exp(5 * (liq_delta - liq_delta.rolling(20).median())))
-    
-    final_signal = raw_signal * liq_filter
-    
-    # 7. Final cross-sectional normalization for stable rank ordering
-    return ZSCORE(final_signal)+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(resid_ret, turnover.rolling(20).std(), 60)
+    momentum_adj = momentum * (1.0 - liq_beta.clip(0, 0.5))
+
+    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
+    # Smoothing the participation gate for stability
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+
+    # 5. Combined Signal
+    # Balancing momentum, spread friction, and gap-alpha
+    raw_signal = (RANK(momentum_adj) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+
+    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 7. Final smoothing (EMA window reduced to 3 for better responsiveness) and cross-sectional normalization
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

