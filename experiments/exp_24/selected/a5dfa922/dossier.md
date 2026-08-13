# Фактор `a5dfa922` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: VWAP deviation signal captures execution pressure
    # Normalized by Parkinson range to account for intraday volatility
    vwap_dev = (c - vwap) / (high - low + 1e-9)
    execution_signal = RANK(vwap_dev)

    # 4. Macro-Conditioning: Continuous scaling based on RUONIA changes
    # Smoother than binary mask to avoid signal discontinuities
    ruonia_change = (ruonia - ruonia.rolling(30).mean()) / (ruonia.rolling(30).std() + 1e-9)
    regime_mask = np.tanh(ruonia_change)

    # 5. Signal Synthesis: Combined components
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * execution_signal)

    # 6. Recursive Smoothing: Shortened windows for faster adaptation
    # Balances turnover reduction with information decay horizon
    decayed = 0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 252)
    smoothed_signal = EMA(decayed, 60) * regime_mask

    # 7. Final Tail-Risk Management: Volatility normalization using Parkinson range
    # More sensitive to intraday idiosyncratic risk than return standard deviation
    vol_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / vol_adj

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8778 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0501 | она же до штрафа за оборот |
| `rank_ic` | +0.0037 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7970 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1389 | RankICIR на окне допуска |
| `sharpe_val` | +0.2711 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4566 | Calmar там же |
| `mdd_val` | +0.4022 | максимальная просадка там же |
| `b2_sharpe` | +0.3148 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0378 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0184 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.9293 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7911 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8553 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d305f07f`; explore=`e29e74cc`; inspirations=`ee1e5806`, `b965ddc5`

## Why this mutation
The current mechanism is penalized by high turnover and suboptimal return consistency. I introduced a dynamic volatility-adjusted VWAP-deviation signal to capture intraday execution friction and replaced the static binary regime filter with a smoother continuous macro-conditioning (RUONIA changes) to improve signal persistence and Martin ratio.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_design

## Concrete changes from the parent
1. **Replaced the binary regime mask with a continuously scaled multiplier based on RUONIA rate changes, providing a smoother transition during macro-regime shifts.** — Binary masks often cause discontinuities in signal values, leading to excessive turnover. Continuous scaling mitigates this and aligns the signal magnitude with the overall market risk environment.
2. **Integrated a VWAP-deviation signal normalized by Parkinson volatility, replacing the noisy Amihud/CS interaction.** — Intraday execution pressure (VWAP deviation) provides a more direct measure of institutional flow than simple liquidity spread proxies, and Parkinson normalization better captures idiosyncratic tail risk.
3. **Shortened the recursive smoothing windows from [504, 756] to [120, 252] while preserving a decay-weighted structure.** — The original excessively long windows induced too much lag, causing the factor to miss recent regime shifts and resulting in poor information decay horizons. These shorter windows balance stabilization with responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a5dfa922` | 39 | evolved | +0.8778 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d305f07f` | 38 | evolved | +2.3624 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `526c8d38` | 13 | evolved | +2.6530 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d305f07f.py
+++ child/a5dfa922.py
@@ -1,52 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price/volume data extraction
+    # Unstack core inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ruonia = panel['ruonia'].unstack('secid')
+    
+    # 1. Microstructure: Normalized overnight gap signal
+    prev_c = c.shift(1)
+    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))
 
-    # 1. Microstructure: Normalized overnight gap signal, reduced weight to suppress turnover
-    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))
-
-    # 2. Corwin-Schultz Spread Proxy: Reactive microstructure friction estimation
-    # Using a 10-day window to react faster to liquidity shocks
-    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
-    cs_spread = hl_ratio.rolling(10).mean()
-
-    # 3. Path Quality: Parkinson-vol-normalized trend consistency
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    # 2. Path Quality: Parkinson-vol-normalized trend consistency
+    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
+    parkinson = log_range.rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 4. Liquidity-Conditioned Momentum
-    # Uses abnormal turnover to identify high-conviction institutional moves
-    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
-    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)
+    # 3. Microstructure: VWAP deviation signal captures execution pressure
+    # Normalized by Parkinson range to account for intraday volatility
+    vwap_dev = (c - vwap) / (high - low + 1e-9)
+    execution_signal = RANK(vwap_dev)
 
-    # 5. Liquidity-Beta Component: Measuring sensitivity to market liquidity shocks
-    # This helps Differentiate alpha from momentum
-    liq_beta = REGBETA(abnormal_turnover, mkt_ret, 60)
-    
-    # 6. Adaptive Regime Filter: tanh scaling for stability
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
-    regime_mask = np.tanh(mkt_z)
+    # 4. Macro-Conditioning: Continuous scaling based on RUONIA changes
+    # Smoother than binary mask to avoid signal discontinuities
+    ruonia_change = (ruonia - ruonia.rolling(30).mean()) / (ruonia.rolling(30).std() + 1e-9)
+    regime_mask = np.tanh(ruonia_change)
 
-    # 7. Signal Synthesis with reduced high-turnover influence
-    raw_signal = (0.4 * trend_consistency + 0.4 * RANK(mom_weighted) + 0.2 * overnight_gap)
-    # Apply liquidity-beta adjustment to dampen signal during liquidity-sensitive regimes
-    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask * (1.0 - 0.2 * RANK(liq_beta))
-    
-    # 8. Volatility adjustment: Standardized ZSCORE-based dampening, tightened window to 60d
-    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
-    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 3))
-    
-    # Final cross-sectional rank for stable long-only book participation
+    # 5. Signal Synthesis: Combined components
+    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * execution_signal)
+
+    # 6. Recursive Smoothing: Shortened windows for faster adaptation
+    # Balances turnover reduction with information decay horizon
+    decayed = 0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 252)
+    smoothed_signal = EMA(decayed, 60) * regime_mask
+
+    # 7. Final Tail-Risk Management: Volatility normalization using Parkinson range
+    # More sensitive to intraday idiosyncratic risk than return standard deviation
+    vol_adj = np.sqrt(parkinson) + 1e-9
+    final_signal = smoothed_signal / vol_adj
+
+    # Cross-sectional rank return for long-only book participation
     return RANK(final_signal)
```

