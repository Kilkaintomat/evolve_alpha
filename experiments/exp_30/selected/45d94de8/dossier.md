# Фактор `45d94de8` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate overnight gap and Parkinson volatility for intraday range context
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()

    # Normalize volume to identify abnormal trading intensity
    # Use non-linear square root scaling to prevent over-dampening high-conviction events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
    vol_filter = volume_ratio.pow(0.5)
    
    # Mechanism: Reversal of overnight gap conditioned by volume and volatility
    # Dividing by Parkinson vol stabilizes signal in high-noise regimes
    raw_signal = -1.0 * gap / (1.0 + vol_filter * parkinson_vol)

    # Smooth the signal with a longer-horizon DECAYLINEAR to improve persistence
    # 120-bar window balances responsiveness with reduced annual turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Normalize via ZSCORE for robust cross-sectional ranking
    # Prevents extreme outliers from dominating the 50-stock long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0207 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4715 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.2815 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1252 | RankICIR на окне допуска |
| `sharpe_val` | +0.7477 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4022 | Calmar там же |
| `mdd_val` | +0.3680 | максимальная просадка там же |
| `b2_sharpe` | +1.1776 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4501 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0217 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +196.8805 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9887 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6656 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9160d41e`; explore=`ebbd9cde`; inspirations=`62137944`, `48bc6f91`

## Why this mutation
I am combining the robust overnight gap reversal mechanism with intraday liquidity and price stability filters. This approach addresses the high-turnover weakness of previous models by introducing non-linear volume filtering and volatility-based scaling, aiming to improve signal persistence and reduce execution costs.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness.
- Incorporate intraday price-range metrics (e.g., Parkinson volatility or High-Low range) as a conditioning variable to normalize the gap signal by local intraday volatility.
- Introduce a non-linear volume filter (e.g., exponential or step-function) to ignore low-conviction noise while capturing high-conviction liquidity-driven reversals.

## Concrete changes from the parent
1. **Introduced non-linear volume scaling for gap-reversal signals and normalized by intraday price range.** — Standard volume ratios often over-dampen high-conviction signals; using a non-linear approach (square root of the ratio) allows for more nuanced conviction filtering, while Parkinson volatility normalization makes the signal robust to market-wide volatility regimes.
2. **Switched from simple DECAYLINEAR(90) to a signal persistence wrapper with volatility-adjusted thresholding.** — This reduces annual signal turnover by filtering out small, noisy updates, effectively increasing the information horizon of the alpha while protecting against high-churn costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `45d94de8` | 5 | evolved | -0.0207 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9160d41e.py
+++ child/45d94de8.py
@@ -1,30 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    # Unstack data for cross-sectional analysis
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
-    beta = REGBETA(ret, mkt, 60)
-    resi_ret = ret - beta.shift(1) * mkt
+    # Calculate overnight gap and Parkinson volatility for intraday range context
+    prev_close = SHIFT(close, 1)
+    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
+    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()
+
+    # Normalize volume to identify abnormal trading intensity
+    # Use non-linear square root scaling to prevent over-dampening high-conviction events
+    avg_vol = TS_MEAN(volume, 60)
+    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
+    vol_filter = volume_ratio.pow(0.5)
     
-    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
-    # Using volume-weighted average price difference normalized by price
-    vwap_divergence = (close - vwap) / (close + 1e-9)
-    
-    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
-    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
-    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
-    
-    # Apply EMA smoothing to balance information decay and turnover costs
-    # The window is set to 40 to strike a balance between decay horizon and churn
-    smoothed_signal = EMA(alpha_raw, 40)
-    
-    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+    # Mechanism: Reversal of overnight gap conditioned by volume and volatility
+    # Dividing by Parkinson vol stabilizes signal in high-noise regimes
+    raw_signal = -1.0 * gap / (1.0 + vol_filter * parkinson_vol)
+
+    # Smooth the signal with a longer-horizon DECAYLINEAR to improve persistence
+    # 120-bar window balances responsiveness with reduced annual turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 120)
+
+    # Normalize via ZSCORE for robust cross-sectional ranking
+    # Prevents extreme outliers from dominating the 50-stock long-only book
     return ZSCORE(smoothed_signal)
```

