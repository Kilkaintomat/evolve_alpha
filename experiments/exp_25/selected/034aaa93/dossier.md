# Фактор `034aaa93` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SIGNEDPOWER, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and volatility analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure pressure: VWAP divergence as proxy for liquidity friction
    vwap_div = (vwap / (close + 1e-9)) - 1.0
    
    # 2. Parkinson Volatility: Capture structural risk using high/low range
    # Parkinson range is a more efficient volatility estimator than returns
    parkinson = (high / (low + 1e-9)).apply(lambda x: x.pow(2)).rolling(20).mean()
    
    # 3. Liquidity conviction: EMA of turnover to weigh the signal
    liq_conviction = EMA(turnover, 20)
    
    # 4. Integrate signals using non-linear interactions
    # Use SIGNEDPOWER to prevent extreme outliers from dominating the cross-section
    # Interactions capture the relationship between liquidity, volatility, and price pressure
    raw_signal = SIGNEDPOWER(vwap_div, 0.5) * SIGNEDPOWER(parkinson, 0.5) * liq_conviction
    
    # 5. Final stabilization: 40-bar smoothing to manage churn
    # Reduced window from 80 to 40 to decrease autocorrelation and capture alpha faster
    smoothed_signal = EMA(raw_signal, 40)
    
    # 6. Rank cross-sectionally for stable long-only book formation
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5396 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4061 | она же до штрафа за оборот |
| `rank_ic` | -0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.9140 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2256 | RankICIR на окне допуска |
| `sharpe_val` | +0.0338 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2103 | Calmar там же |
| `mdd_val` | +0.5232 | максимальная просадка там же |
| `b2_sharpe` | -1.4890 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2386 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0842 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.3926 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9430 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`160bad77`; explore=`0e58b71c`; inspirations=`31091869`, `9b5cb58a`

## Why this mutation
I am shifting the mechanism towards a trend-following microstructure factor that leverages the price-range volatility (Parkinson) to replace redundant gap components. By using non-linear signal interaction (signed power) and reducing the smoothing window, I aim to lower autocorrelation and capture higher-frequency reversal tendencies while maintaining turnover control.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal has near-zero RankIC despite positive selection PnL. The components (VWAP, gap, liq_beta) are likely noisy or misaligned. Replace simple additive ZSCORE with non-linear interactions or volatility-scaled products.
- [signal_mechanism] (beneficial) (high): Current momentum-style gap (EMA(20)) and liq_beta (CORR 20) are redundant with existing momentum families. Introduce a price-range volatility or Parkinson range component to capture microstructure risk distinct from returns.
- [turnover_optimization] (rigid) (medium): Factor autocorrelation (0.997) is excessively high, leading to sub-optimal turnover (13.7). Reduce the 80-bar EMA smoothing window to allow faster response to liquidity shifts while maintaining stability.

## Concrete changes from the parent
1. **Replaced the simple additive ZSCORE signal fusion with a non-linear interaction using SIGNEDPOWER, and integrated a Parkinson-range volatility measure for microstructure characterization.** — Standard additive models often drown out strong signals with noise from redundant inputs; non-linear interactions help isolate structural relationships. Parkinson range captures volatility dynamics without the noise of daily return-based measures.
2. **Reduced the final smoothing window (EMA) from 80 bars to 40 bars to lower excessive signal lag.** — High autocorrelation (0.997) indicates the signal is too slow to react; 40 bars balances the need for low churn with the requirement to respond to meaningful market information transitions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `034aaa93` | 26 | evolved | -2.5396 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `160bad77` | 10 | evolved | -0.5198 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9b71c39e` | 9 | evolved | -0.1923 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3adc06e7` | 8 | evolved | +1.9748 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/160bad77.py
+++ child/034aaa93.py
@@ -1,37 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE
+from helper import RANK, ZSCORE, EMA, SIGNEDPOWER, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs: Prices for technicals, Volume/Value for Liquidity, USDRUB for macro regime
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    # Extract core inputs for microstructure and volatility analysis
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # 1. Amihud-inspired illiquidity penalty
-    # High Price Range / Value turnover indicates microstructure friction
-    illiquidity = (h - l) / (val + 1e-9)
-    liquidity_score = RANK(illiquidity)
+    # 1. Microstructure pressure: VWAP divergence as proxy for liquidity friction
+    vwap_div = (vwap / (close + 1e-9)) - 1.0
     
-    # 2. Price momentum conditioned on abnormal volume
-    # Capture persistence while scaling by liquidity to avoid trapping the book
-    adv60 = TS_MEAN(v, 60)
-    abn_vol = v / (adv60 + 1e-9)
-    price_mom = RANK(c / c.shift(20) - 1.0)
-    signal = price_mom * RANK(abn_vol)
+    # 2. Parkinson Volatility: Capture structural risk using high/low range
+    # Parkinson range is a more efficient volatility estimator than returns
+    parkinson = (high / (low + 1e-9)).apply(lambda x: x.pow(2)).rolling(20).mean()
     
-    # 3. Macro regime conditioning
-    # Interact signal with USDRUB sensitivity to capture macro-beta
-    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
+    # 3. Liquidity conviction: EMA of turnover to weigh the signal
+    liq_conviction = EMA(turnover, 20)
     
-    # 4. Final alpha integration and turnover control
-    # Apply 120-day decay to enforce persistence (low churn)
-    raw_alpha = signal * (1.0 - 0.5 * liquidity_score) * macro_sensitivity
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
+    # 4. Integrate signals using non-linear interactions
+    # Use SIGNEDPOWER to prevent extreme outliers from dominating the cross-section
+    # Interactions capture the relationship between liquidity, volatility, and price pressure
+    raw_signal = SIGNEDPOWER(vwap_div, 0.5) * SIGNEDPOWER(parkinson, 0.5) * liq_conviction
     
-    # 5. Cross-sectional ranking for long-only book selection
-    return RANK(smoothed_alpha)+    # 5. Final stabilization: 40-bar smoothing to manage churn
+    # Reduced window from 80 to 40 to decrease autocorrelation and capture alpha faster
+    smoothed_signal = EMA(raw_signal, 40)
+    
+    # 6. Rank cross-sectionally for stable long-only book formation
+    return RANK(smoothed_signal)
```

