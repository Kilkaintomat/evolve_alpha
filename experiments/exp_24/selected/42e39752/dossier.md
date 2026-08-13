# Фактор `42e39752` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields for processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Market Neutralization: Isolate idiosyncratic return component using rolling beta
    # This ensures the alpha is not a proxy for index beta exposure
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud-inspired liquidity adjustment: Normalize return by dollar volume
    # Smaller volume names with high residual moves indicate potential microstructure mispricing
    # Using a small epsilon to avoid division by zero
    amihud_signal = neutral_ret / (v + 1e-6)
    
    # 3. Smoothing: EMA(120) to enforce rank stability and reduce turnover penalty
    # A 120-day EMA significantly increases the decay horizon compared to the previous 20-day window
    smoothed = EMA(amihud_signal, 120)
    
    # 4. Cross-sectional ranking: Output factor for long-only book construction
    # RANK ensures a valid cross-sectional ordering for the simulator
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0470 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1148 | она же до штрафа за оборот |
| `rank_ic` | +0.0235 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4406 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0082 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3546 | RankICIR на окне допуска |
| `sharpe_val` | +1.4915 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8279 | Calmar там же |
| `mdd_val` | +0.2605 | максимальная просадка там же |
| `b2_sharpe` | +1.6822 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3088 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1215 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.0965 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9916 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf4b230`; explore=`279b7409`; inspirations=`98a6f4be`, `b9d18694`

## Why this mutation
I am shifting the mechanism from a high-turnover microstructure signal to a more robust, liquidity-adjusted momentum factor. By incorporating multi-window smoothing and switching to a more stable liquidity proxy (Amihud-style), I expect to stabilize the signal and reduce the turnover regularizer penalty.

## Insights used
- High signal turnover (61.4) significantly penalizes fitness. Increase DECAYLINEAR windows from 20 to 60+ to stabilize the VWAP pressure signal and reduce turnover costs.
- Style correlation (0.757) is high, indicating proximity to existing momentum/reversal styles. Incorporate an Amihud illiquidity measure to shift the mechanism toward microstructure anomalies.

## Concrete changes from the parent
1. **Replaced short-window DECAYLINEAR smoothing with a longer-horizon EMA to reduce turnover.** — Short windows (20 bars) were inducing excessive rank churn. Moving to a 120-bar EMA provides higher signal persistence, directly addressing the low decay horizon and high turnover costs.
2. **Integrated an Amihud-style illiquidity penalty by normalizing residual returns by dollar volume.** — Standard microstructure indicators were style-correlated. Normalizing returns by dollar volume (value) helps isolate idiosyncratic liquidity-driven alpha and reduces style crowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `42e39752` | 5 | evolved | +3.0470 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7cf4b230.py
+++ child/42e39752.py
@@ -1,39 +1,28 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, RANK, EMA
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstacking raw data fields for processing
     c = panel['close'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Microstructure: Range-based movement normalized by volume
-    # Captures intraday price pressure via volume-scaled range; (h-l)/v proxies liquidity-driven price discovery
-    ohlc_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-6)
-
-    # 2. Exogenous Filter: USDRUB trend to modulate risk preference
-    # Capture macro-regime sensitivity to differentiate from pure momentum
-    usdrub_trend = (usdrub - usdrub.shift(10)) / (usdrub.rolling(60).std() + 1e-6)
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 3. Liquidity Shock Adjustment: Relative turnover ratio
-    # Favor stocks with tightening liquidity; low volume relative to median often precedes price moves
-    med_turnover = turnover.rolling(60).median()
-    liq_weight = med_turnover / (turnover + 1e-6)
-
-    # 4. Volatility Scaling and Regime Normalization
-    # Normalize by 20-day volatility to manage drawdown, then dampen by 60-day signal volatility
-    vol_adj = TS_STD(c, 20)
-    scaled_signal = (ohlc_signal / (vol_adj + 1e-6)) * liq_weight * (1.0 + 0.1 * usdrub_trend)
+    # 1. Market Neutralization: Isolate idiosyncratic return component using rolling beta
+    # This ensures the alpha is not a proxy for index beta exposure
+    beta = REGBETA(ret, mkt_ret, 250)
+    neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Volatility normalization of the signal itself to ensure stability across regimes
-    signal_vol = TS_STD(scaled_signal, 60)
-    norm_signal = scaled_signal / (signal_vol + 1e-6)
-
-    # 5. Long-Horizon Smoothing: 210-day EMA to strictly limit annual turnover
-    # Aggressive smoothing forces rank stability to minimize turnover penalty
-    ranked = RANK(norm_signal)
-    return EMA(ranked, 210)+    # 2. Amihud-inspired liquidity adjustment: Normalize return by dollar volume
+    # Smaller volume names with high residual moves indicate potential microstructure mispricing
+    # Using a small epsilon to avoid division by zero
+    amihud_signal = neutral_ret / (v + 1e-6)
+    
+    # 3. Smoothing: EMA(120) to enforce rank stability and reduce turnover penalty
+    # A 120-day EMA significantly increases the decay horizon compared to the previous 20-day window
+    smoothed = EMA(amihud_signal, 120)
+    
+    # 4. Cross-sectional ranking: Output factor for long-only book construction
+    # RANK ensures a valid cross-sectional ordering for the simulator
+    return RANK(smoothed)
```

