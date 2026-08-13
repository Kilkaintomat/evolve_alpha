# Фактор `049c255c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and context data for alpha computation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization: Isolate idiosyncratic momentum components
    # Use 250-bar rolling beta to ensure beta neutralization is responsive to market regime shifts
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure Price Pressure: Normalize price deviation from VWAP by trailing volatility
    # This measures whether price is overextended relative to its recent volatility, a core microstructure anomaly
    price_pressure = (close / vwap - 1)
    vol_adj_pressure = price_pressure / (TS_STD(close, 20) + 1e-9)

    # 3. Combine idiosyncratic return with pressure for alpha signal
    # Combining these captures both trending idiosyncratic strength and mean-reversion pressure
    raw_signal = resid_ret + 0.5 * vol_adj_pressure

    # 4. Smoothing and Persistence: Use DECAYLINEAR to prioritize recent data
    # This reduces signal churn (turnover) and ensures the signal remains valid for the T+1 execution lag
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Final Cross-sectional Rank
    # Standardizing via rank ensures robustness for the beta-neutral long-short book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2972 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.1182 | она же до штрафа за оборот |
| `rank_ic` | +0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7009 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2227 | RankICIR на окне допуска |
| `sharpe_val` | +1.0536 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2002 | Calmar там же |
| `mdd_val` | +0.3378 | максимальная просадка там же |
| `b2_sharpe` | +2.9749 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5607 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0644 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.5939 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8969 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`def4d358`; explore=`1d125e63`; inspirations=`6ce2197e`, `26fc585b`

## Why this mutation
The previous implementation failed due to extreme noise and high turnover. I have replaced the unstable Amihud liquidity interaction with a volatility-normalized price-VWAP deviation, integrated a decay-linear smoothing mechanism to prioritize recent information, and ensured the beta-residualization is more robust by using a trailing regbeta to isolate idiosyncratic alpha.

## Insights used
- turnover_reduction
- mechanism_diversification
- signal_horizon

## Concrete changes from the parent
1. **Replaced high-volatility liquidity interaction with a volatility-adjusted price-to-VWAP pressure signal.** — Volatility-adjusted metrics are more stable than raw liquidity proxies, preventing noise in low-turnover regimes and improving rank consistency.
2. **Switched from simple 10-bar EMA to DECAYLINEAR(..., 20) for factor smoothing.** — DECAYLINEAR assigns higher weights to recent observations compared to EMA, allowing the signal to react faster to recent alpha shifts while maintaining the necessary persistence to reduce turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `049c255c` | 4 | evolved | -3.2972 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `def4d358` | 3 | evolved | -1.4935 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/def4d358.py
+++ child/049c255c.py
@@ -1,33 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, RANK, SHIFT
+from helper import REGBETA, RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and volume components
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = SHIFT(c, 1)
-    vol = panel['volume'].unstack('secid')
+    # Extract necessary price, volume, and context data for alpha computation
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # Intraday momentum: close/open - 1
-    # Overnight gap: open/previous close - 1
-    intraday_p = (c / o) - 1
-    overnight_p = (o / prev_c) - 1
+    # 1. Beta-residualization: Isolate idiosyncratic momentum components
+    # Use 250-bar rolling beta to ensure beta neutralization is responsive to market regime shifts
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # Price pressure relative to VWAP
-    price_pressure = (c / vwap) - 1
+    # 2. Microstructure Price Pressure: Normalize price deviation from VWAP by trailing volatility
+    # This measures whether price is overextended relative to its recent volatility, a core microstructure anomaly
+    price_pressure = (close / vwap - 1)
+    vol_adj_pressure = price_pressure / (TS_STD(close, 20) + 1e-9)
 
-    # Combine components with liquidity weight (volume inverse proxy)
-    # Normalizing by volume helps suppress noise in low-liquidity bars
-    # We use a simple aggregate to capture the price-volume interplay
-    # Signal = (Intraday + Overnight + Pressure) / (1 + log(volume))
-    combined = (intraday_p + overnight_p + price_pressure) / (1 + vol.apply(lambda x: x.apply(lambda y: 0 if y <= 0 else 0.1 * y)))
+    # 3. Combine idiosyncratic return with pressure for alpha signal
+    # Combining these captures both trending idiosyncratic strength and mean-reversion pressure
+    raw_signal = resid_ret + 0.5 * vol_adj_pressure
 
-    # Smoothing the signal ensures persistence (low turnover)
-    # A 40-bar EMA reduces noise spikes and helps survive T+1 execution lag
-    smoothed = EMA(combined, 40)
+    # 4. Smoothing and Persistence: Use DECAYLINEAR to prioritize recent data
+    # This reduces signal churn (turnover) and ensures the signal remains valid for the T+1 execution lag
+    smoothed = DECAYLINEAR(raw_signal, 20)
 
-    # ZSCORE standardizes the signal across the universe
-    # This ensures consistency for the book projection process
-    return ZSCORE(smoothed)+    # 5. Final Cross-sectional Rank
+    # Standardizing via rank ensures robustness for the beta-neutral long-short book construction
+    return RANK(smoothed)
```

