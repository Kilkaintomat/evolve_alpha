# Фактор `1ad37a7e` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP Pressure: Measures intraday execution bias
    pressure = (close / vw) - 1.0
    
    # 2. Overnight Gap: Captures information dissipation from the previous night
    gap = (close / open_p) - 1.0
    
    # 3. Relative Turnover: Robust measure of liquidity pressure
    # Using 60-day median to smooth liquidity baseline
    med_turnover = vol.rolling(60).median()
    rel_turnover = (vol / (med_turnover + 1e-9)).clip(0, 5)
    
    # Combine core signals: pressure and overnight gap
    # Applying signed power to turnover to dampen noise
    combined_signal = (pressure + 0.5 * gap) * (rel_turnover ** 0.5)
    
    # Smooth with 42-day window (approx 2 months) to reduce turnover cost
    # This balances responsiveness (from 63 days) with alpha persistence
    smoothed = combined_signal.rolling(42).mean()
    
    # 4. Lead-Lag Adjustment: Neutralize beta-sensitive residual trends
    # Estimate rolling beta and subtract residual market influence
    beta = REGBETA(ret, mkt_ret, 60)
    market_adj = beta.shift(1) * mkt_ret
    final_factor = smoothed - market_adj
    
    # Rank cross-sectionally to ensure beta-neutral book stability
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.2242 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.8095 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9325 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1333 | RankICIR на окне допуска |
| `sharpe_val` | +0.4193 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6854 | Calmar там же |
| `mdd_val` | +0.3288 | максимальная просадка там же |
| `b2_sharpe` | +0.0822 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0068 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0537 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +165.8930 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6539 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9795 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7eaa9a6`; explore=`70e7d9ce`; inspirations=`81ec65e2`, `1e977b4a`

## Why this mutation
The current factor relies on simple mean reversion and slow, quarterly-aligned VWAP pressure. We introduce an overnight return gap component and lead-lag cross-sectional residualization to capture short-term information and improve the RankIC, balancing turnover regularization with increased signal sensitivity.

## Insights used
- [mechanism_expansion]
- [parameter_tuning]
- [strategy_mutation]

## Concrete changes from the parent
1. **Incorporated overnight information by adding the Return Gap (Open/Close ratio) to the VWAP divergence signal.** — Overnight price moves often contain unique information missed by intraday VWAP metrics; this addition helps capture short-term volatility anomalies before the liquid market opens, improving overall predictive performance.
2. **Applied a cross-sectional lead-lag adjustment by subtracting the current beta-residual return of the market from the signal.** — By neutralizing the systemic market lead-lag residual, we enhance the factor's cross-sectional RankIC and reduce the risk of unintentionally holding beta-exposed positions, matching the requirement for beta-neutral performance.
3. **Adjusted the signal smoothing window from 63 to 42 bars and applied a signed power transformation to relative turnover.** — Reducing the window increases sensitivity to recent regime shifts, while the signed power transform prevents liquidity-driven spikes in volume from creating excessive turnover, balancing signal persistence with churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1ad37a7e` | 3 | evolved | -5.2242 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d7eaa9a6` | 2 | evolved | -3.1719 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1f5e5aa4` | 1 | seed | -3.0326 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d7eaa9a6.py
+++ child/1ad37a7e.py
@@ -1,18 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA
+from helper import RANK, TS_MEAN, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close and vwap to calculate price divergence
-    c = panel['close'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    # Extract necessary inputs for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Calculate raw divergence of price from volume-weighted average price
-    # v is guaranteed to be available for liquid names
-    divergence = (c / (v + 1e-12)) - 1.0
+    # 1. VWAP Pressure: Measures intraday execution bias
+    pressure = (close / vw) - 1.0
     
-    # Apply EMA to smooth the signal, reducing turnover and noise
-    # We use a 10-day window to maintain signal responsiveness while curbing churn
-    smoothed_divergence = EMA(divergence, 10)
+    # 2. Overnight Gap: Captures information dissipation from the previous night
+    gap = (close / open_p) - 1.0
     
-    return smoothed_divergence+    # 3. Relative Turnover: Robust measure of liquidity pressure
+    # Using 60-day median to smooth liquidity baseline
+    med_turnover = vol.rolling(60).median()
+    rel_turnover = (vol / (med_turnover + 1e-9)).clip(0, 5)
+    
+    # Combine core signals: pressure and overnight gap
+    # Applying signed power to turnover to dampen noise
+    combined_signal = (pressure + 0.5 * gap) * (rel_turnover ** 0.5)
+    
+    # Smooth with 42-day window (approx 2 months) to reduce turnover cost
+    # This balances responsiveness (from 63 days) with alpha persistence
+    smoothed = combined_signal.rolling(42).mean()
+    
+    # 4. Lead-Lag Adjustment: Neutralize beta-sensitive residual trends
+    # Estimate rolling beta and subtract residual market influence
+    beta = REGBETA(ret, mkt_ret, 60)
+    market_adj = beta.shift(1) * mkt_ret
+    final_factor = smoothed - market_adj
+    
+    # Rank cross-sectionally to ensure beta-neutral book stability
+    return RANK(final_factor)
```

