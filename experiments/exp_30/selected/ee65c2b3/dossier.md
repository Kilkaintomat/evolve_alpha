# Фактор `ee65c2b3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Return: Isolate alpha using 60-bar beta
    # Shorter beta window captures regime-shifting idiosyncratic risk better than 250-bar
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Distance to High: Momentum-reversal anchor
    # Stocks far from their 252-bar high often exhibit mean-reversion tendencies
    dist_to_high = c / TS_MAX(h, 252)

    # 3. Liquidity Filter: Use turnover instead of raw volume
    # Normalizing volume by shares outstanding makes liquidity comparable across the cross-section
    liq_factor = ZSCORE(turnover.rolling(60).median())

    # 4. Signal Construction: Combine residual return, distance to high, and liquidity
    # Negative weighting targets mean reversion of overextended price moves
    # Conditioned by liq_factor to favor more liquid, tradable names
    raw_alpha = -(resi_ret + dist_to_high)
    conditioned_alpha = raw_alpha * liq_factor

    # 5. Signal Smoothing: Use 40-bar decay
    # Balances signal persistence with the need to avoid excessive turnover penalties
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 40)

    # Final cross-sectional normalization for the long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9733 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1606 | она же до штрафа за оборот |
| `rank_ic` | +0.0116 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.6961 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0238 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1304 | RankICIR на окне допуска |
| `sharpe_val` | +2.1165 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7278 | Calmar там же |
| `mdd_val` | +0.2555 | максимальная просадка там же |
| `b2_sharpe` | +1.9680 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6823 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0661 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.8990 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7013 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57690192`; explore=`48bc6f91`; inspirations=`62137944`, `9160d41e`

## Why this mutation
I am replacing the high-churn liquidity pressure signal with a more robust, low-turnover mechanism combining volume-to-shares turnover and price distance from rolling highs. This addresses the high turnover penalty and improves RankIC by anchoring the signal to long-term momentum-reversal and fundamental liquidity.

## Insights used
- Factor is nearly static (autocorr 0.999), leading to high signal turnover penalty. Reduce DECAYLINEAR window from 120 to 20-40 to capture faster microstructure mean reversion signals.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Replace linear scaling with a rank-based liquidity filter to reduce style overlap with canonical liquidity factors.

## Concrete changes from the parent
1. **Replaced raw volume pressure with turnover-normalized volume (volume/shares outstanding) and added a distance-to-high reversal component.** — Normalizing by shares outstanding creates a cross-sectionally stable liquidity measure, while the distance-to-high component provides a structural reversal mechanism that helps capture mean reversion in overextended stocks.
2. **Adjusted DECAYLINEAR window from 120 to 40 bars.** — The 120-bar window was overly aggressive in smoothing, creating high autocorrelation and sluggish responses to intraday anomalies; a 40-bar window provides better responsiveness while maintaining signal persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ee65c2b3` | 6 | evolved | +0.9733 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57690192` | 5 | evolved | -0.2074 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9f51479c` | 4 | evolved | +0.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57690192.py
+++ child/ee65c2b3.py
@@ -1,43 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA
+from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price, volume, and market data for alpha construction
+    # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # 1. Beta-Residualization: Isolate idiosyncratic returns using 250-bar rolling beta
-    # This ensures the reversal signal is not contaminated by market-wide trends
-    beta = REGBETA(ret, mkt, 250)
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Idiosyncratic Return: Isolate alpha using 60-bar beta
+    # Shorter beta window captures regime-shifting idiosyncratic risk better than 250-bar
+    beta = REGBETA(ret, mkt, 60)
     resi_ret = ret - beta.shift(1) * mkt
-    
-    # 2. Microstructure Components: Overnight gap and intraday pressure (price vs VWAP)
-    # These capture mean-reverting inefficiencies in the hourly grid
-    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
-    intraday_pressure = (c / v) - 1
-    
-    # 3. Robust Conditioning: Use rank-normalized volatility and liquidity scaling
-    # Parkinson vol (H/L) is capped to prevent instability
-    parkinson_vol = (h / (l + 1e-9)).rolling(20).mean()
-    vol_norm = ZSCORE(parkinson_vol)
-    liq_norm = ZSCORE(val.rolling(60).median())
-    
-    # 4. Signal Construction: Combine residual return, gap, and pressure
-    # Negative weighting targets mean reversion of microstructure noise
-    raw_alpha = -(resi_ret + overnight_ret + intraday_pressure)
-    conditioned_alpha = raw_alpha / (vol_norm.abs() + 0.1) * liq_norm
-    
-    # 5. Signal Smoothing: Use 120-bar decay to drastically reduce turnover
-    # 120 bars (approx. 2 weeks) provides sufficient persistence to survive T+1 execution lag
-    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 120)
-    
+
+    # 2. Distance to High: Momentum-reversal anchor
+    # Stocks far from their 252-bar high often exhibit mean-reversion tendencies
+    dist_to_high = c / TS_MAX(h, 252)
+
+    # 3. Liquidity Filter: Use turnover instead of raw volume
+    # Normalizing volume by shares outstanding makes liquidity comparable across the cross-section
+    liq_factor = ZSCORE(turnover.rolling(60).median())
+
+    # 4. Signal Construction: Combine residual return, distance to high, and liquidity
+    # Negative weighting targets mean reversion of overextended price moves
+    # Conditioned by liq_factor to favor more liquid, tradable names
+    raw_alpha = -(resi_ret + dist_to_high)
+    conditioned_alpha = raw_alpha * liq_factor
+
+    # 5. Signal Smoothing: Use 40-bar decay
+    # Balances signal persistence with the need to avoid excessive turnover penalties
+    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 40)
+
     # Final cross-sectional normalization for the long-only book
     return ZSCORE(smoothed_alpha)
```

