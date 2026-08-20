# Фактор `f8cd0c20` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Capture Overnight vs Intraday Drift
    # Overnight gap captures informational drift; intraday captures session momentum.
    overnight = np.log((o / prev_c).replace(0, np.nan))
    intraday = np.log((c / o).replace(0, np.nan))
    
    # 2. Amihud liquidity ratio for cross-sectional conviction
    # Idiosyncratic liquidity friction helps weight momentum conviction
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    conviction = 1.0 / (amihud + 1e-9)

    # 3. Factor components: Combine drift with conviction
    # Use rank-based normalization to prevent outlier dominance
    raw_signal = (overnight + intraday) * RANK(conviction)

    # 4. Temporal Smoothing: Reduced to 40 days to improve responsiveness/decay
    smoothed_signal = EMA(raw_signal, 40)

    # 5. Beta-Neutralization
    # Remove market beta component to isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampen the factor intensity during high volatility regimes to stabilize performance
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional rank for stable, robust portfolio construction
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2331 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3157 | она же до штрафа за оборот |
| `rank_ic` | +0.0113 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9974 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0015 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1922 | RankICIR на окне допуска |
| `sharpe_val` | +0.6021 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7787 | Calmar там же |
| `mdd_val` | +0.3477 | максимальная просадка там же |
| `b2_sharpe` | +0.9769 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1530 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0637 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +219.5008 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4363 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44c94f0c`; explore=`b64be66d`; inspirations=`eb40344a`, `a202babd`

## Why this mutation
I am merging the robust drift-based momentum from the second parent with a refined, faster microstructure-based liquidity mechanism to improve the decay horizon and signal turnover. By replacing the overly slow 252-day EMA with a responsive 40-day EMA and introducing a rank-based liquidity-conviction filter, the factor will balance structural persistence with better reactivity.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses a 252-day EMA for smoothing, which is too slow (Autocorr 0.731). Reduce EMA window to 20-60 days to better capture recent alpha and improve RankICIR.
- [turnover_optimization][fragile][medium]: Annual turnover (118.1) is high, resulting in a 0.295 penalty. The current EMA(252) smoothing is inefficient. Introduce a stronger rank-based decay or reduce turnover by capping signal volatility.
- [strategy_mutation][beneficial][high]: Incorporate intraday microstructure metrics like Corwin-Schultz spread or Amihud liquidity instead of simple log-returns to replace the saturated momentum logic and improve style_max_corr (0.511).

## Concrete changes from the parent
1. **Replaced the slow 252-day EMA with a 40-day EWMA and introduced rank-based liquidity filtering.** — High turnover and low signal responsiveness were linked to the excessively long EMA window. A 40-day span balances the need for alpha decay with turnover reduction.
2. **Integrated an Amihud liquidity ratio as a cross-sectional filter for the momentum signal.** — Momentum signals often suffer from liquidity noise; weighting by Amihud ensures the signal captures institutional trend persistence rather than retail-driven volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f8cd0c20` | 14 | evolved | -0.2331 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `44c94f0c` | 13 | evolved | +0.4009 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/44c94f0c.py
+++ child/f8cd0c20.py
@@ -1,47 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, LOG, RANK, TS_RANK, TS_MEAN, TS_STD
+from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector operations across secid
-    close = panel['close'].unstack('secid')
-    open_px = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Core price and volume data
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
-    close_lag = close.shift(1)
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # 1. Capture Overnight vs Intraday Drift
+    # Overnight gap captures informational drift; intraday captures session momentum.
+    overnight = np.log((o / prev_c).replace(0, np.nan))
+    intraday = np.log((c / o).replace(0, np.nan))
     
-    # 1. Overnight Gap Factor: captures non-trading hour momentum.
-    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
-    rel_vol = vol / vol.rolling(60).mean()
-    gap_signal = EMA(overnight_gap * rel_vol, 20)
+    # 2. Amihud liquidity ratio for cross-sectional conviction
+    # Idiosyncratic liquidity friction helps weight momentum conviction
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
+    conviction = 1.0 / (amihud + 1e-9)
+
+    # 3. Factor components: Combine drift with conviction
+    # Use rank-based normalization to prevent outlier dominance
+    raw_signal = (overnight + intraday) * RANK(conviction)
+
+    # 4. Temporal Smoothing: Reduced to 40 days to improve responsiveness/decay
+    smoothed_signal = EMA(raw_signal, 40)
+
+    # 5. Beta-Neutralization
+    # Remove market beta component to isolate idiosyncratic alpha
+    beta_val = REGBETA(ret, mkt, 60)
+    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
     
-    # 2. Daily Parkinson Range Volatility: captures intraday range risk.
-    log_range = LOG(high / low)
-    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
-    
-    # 3. Amihud liquidity ratio: captures price impact per unit volume.
-    # More robust than Corwin-Schultz for identifying liquidity friction.
-    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
-    
-    # 4. Short-term Reversal: 5-day return rank.
-    # Strengthened signal by prioritizing it in final composition.
-    reversal = -TS_RANK(ret, 5)
-    
-    # 5. Adaptive Scaling to ensure stability across regimes.
-    def adaptive_scale(s):
-        low_q = s.rolling(60).quantile(0.05)
-        high_q = s.rolling(60).quantile(0.95)
-        return (s - low_q) / (high_q - low_q + 1e-9)
+    # 6. Regime-Contingent Volatility Scaling
+    # Dampen the factor intensity during high volatility regimes to stabilize performance
+    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
+    final_signal = neutral_signal * vol_gate
 
-    # 6. Composite Signal Construction: ZSCORE components with heightened reversal weight.
-    # Reversal weight boosted to leverage its status as the strongest alpha source.
-    comp = ZSCORE(gap_signal) - 0.5 * ZSCORE(adaptive_scale(parkinson_vol)) + 0.5 * ZSCORE(adaptive_scale(amihud)) + 2.0 * ZSCORE(reversal)
-    
-    # 7. Final Smoothing reduced to 15 to improve recency/responsiveness.
-    smoothed_signal = EMA(comp, 15)
-    
-    return RANK(smoothed_signal)+    # Final cross-sectional rank for stable, robust portfolio construction
+    return RANK(final_signal)
```

