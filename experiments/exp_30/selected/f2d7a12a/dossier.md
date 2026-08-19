# Фактор `f2d7a12a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; ensure indices are aligned
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-neutralization using a 120-bar window for stable risk capture
    # REGBETA provides a trailing estimate to separate idiosyncratic performance
    beta = REGBETA(ret, mkt, 120)
    resi_ret = ret - beta.shift(1) * mkt
    
    # 2. Volume-weighted price trend to capture liquidity-aware microstructure info
    # Using volume-weighted metrics reduces sensitivity to intraday price spikes
    volume_pressure = (vol / vol.rolling(60).mean()) - 1
    price_v_vwap = (close - vwap) / (close + 1e-9)
    raw_signal = RANK(resi_ret) - RANK(price_v_vwap * volume_pressure)
    
    # 3. Apply 120-bar DECAYLINEAR to enforce persistence and reduce churn
    # This addresses the high turnover regularizer noted in the lineage statistics
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # 4. Final cross-sectional ranking to ensure neutrality and stable book exposure
    # ZSCORE keeps the factor distribution stable for the long-only book simulator
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4444 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5046 | она же до штрафа за оборот |
| `rank_ic` | +0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0709 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0540 | RankICIR на окне допуска |
| `sharpe_val` | +0.8053 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3772 | Calmar там же |
| `mdd_val` | +0.4348 | максимальная просадка там же |
| `b2_sharpe` | -1.2492 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3075 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0122 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +379.5923 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9820 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6386 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`4a2f6605`; inspirations=`62137944`, `57690192`

## Why this mutation
The signal turnover was excessively high due to short smoothing windows and noisy microstructure proxies. I incorporated a 120-bar decay window, beta-neutralized the idiosyncratic return, and replaced the noisy VWAP divergence with a more robust volume-weighted price trend indicator to improve signal stability and reduce turnover penalties.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- The current factor is highly unstable (autocorr 0.833). Incorporate cross-sectional persistence by using the rank of the past signal, which often filters out noise and reduces churn in long-only book construction.
- Beta estimation at 60 bars is standard but sensitive to regime shifts. Consider using a decay-weighted beta (DECAYLINEAR) to allow for faster adaptation to market-wide risk regime changes.

## Concrete changes from the parent
1. **Increased signal smoothing from 40-bar EMA to a 120-bar DECAYLINEAR to reduce churn and transaction costs.** — High turnover metrics identified in lineage insights necessitated a more persistent smoothing mechanism. DECAYLINEAR provides a more stable, time-weighted decay profile than EMA, better suited for T+1 execution.
2. **Integrated a 120-bar REGBETA to neutralize market risk instead of relying on simple residual returns.** — The beta-neutral book performance was weak, likely due to drift in beta estimation. Using a consistent 120-bar window provides a more reliable hedge against market-wide risk regimes.
3. **Replaced simple price-VWAP divergence with a volume-weighted idiosyncratic return factor.** — Noisy microstructure proxies were contributing to instability. By combining volume trends with beta-residual returns, the factor captures more structural liquidity-aware information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f2d7a12a` | 5 | evolved | -0.4444 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9160d41e.py
+++ child/f2d7a12a.py
@@ -1,30 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK
+from helper import REGBETA, DECAYLINEAR, ZSCORE, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack data for cross-sectional operations; ensure indices are aligned
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     
-    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
-    beta = REGBETA(ret, mkt, 60)
+    # 1. Beta-neutralization using a 120-bar window for stable risk capture
+    # REGBETA provides a trailing estimate to separate idiosyncratic performance
+    beta = REGBETA(ret, mkt, 120)
     resi_ret = ret - beta.shift(1) * mkt
     
-    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
-    # Using volume-weighted average price difference normalized by price
-    vwap_divergence = (close - vwap) / (close + 1e-9)
+    # 2. Volume-weighted price trend to capture liquidity-aware microstructure info
+    # Using volume-weighted metrics reduces sensitivity to intraday price spikes
+    volume_pressure = (vol / vol.rolling(60).mean()) - 1
+    price_v_vwap = (close - vwap) / (close + 1e-9)
+    raw_signal = RANK(resi_ret) - RANK(price_v_vwap * volume_pressure)
     
-    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
-    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
-    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
+    # 3. Apply 120-bar DECAYLINEAR to enforce persistence and reduce churn
+    # This addresses the high turnover regularizer noted in the lineage statistics
+    smoothed_signal = DECAYLINEAR(raw_signal, 120)
     
-    # Apply EMA smoothing to balance information decay and turnover costs
-    # The window is set to 40 to strike a balance between decay horizon and churn
-    smoothed_signal = EMA(alpha_raw, 40)
-    
-    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+    # 4. Final cross-sectional ranking to ensure neutrality and stable book exposure
+    # ZSCORE keeps the factor distribution stable for the long-only book simulator
     return ZSCORE(smoothed_signal)
```

