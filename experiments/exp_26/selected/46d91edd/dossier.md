# Фактор `46d91edd` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud Liquidity Proxy: Capture liquidity risk premiums
    # High value/volume ratio relative to return indicates price impact per unit of volume
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(30).mean()

    # 3. Macro Regime Gate: Scale signal by USDRUB trend to handle macro-exposure risk
    # Reducing exposure when USDRUB trends against the market helps drawdown management
    usr_trend = (usdrub / usdrub.shift(20)) - 1
    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(60).mean())

    # 4. Integrate Mechanism: Combine Liquidity Risk with Momentum and Regime Gate
    # Using DECAYLINEAR for persistence and low turnover
    raw_signal = resid_ret * amihud * regime_gate
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Cross-sectional Ranking: Final alpha generation for the beta-neutral book
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5842 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6592 | она же до штрафа за оборот |
| `rank_ic` | +0.0211 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9995 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2111 | RankICIR на окне допуска |
| `sharpe_val` | +0.4429 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5875 | Calmar там же |
| `mdd_val` | +0.3933 | максимальная просадка там же |
| `b2_sharpe` | +1.0020 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1987 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1409 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.9999 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9652 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6838 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`892fab0c`; explore=`31e8b761`; inspirations=`bbad8201`, `118a7db1`

## Why this mutation
The refined factor integrates microstructure-based liquidity signals (Amihud) to lower style correlation and uses a lower-churn DECAYLINEAR operator to improve signal persistence and reduce turnover. Incorporating a regime-switching gate based on USDRUB trends addresses the observed Martin_recency issues by scaling participation during macro volatility.

## Insights used
- The current factor uses 60-day price trends which are highly correlated with momentum anchors (style_max_corr=0.716). Introduce a microstructure-based component like bid-ask spread proxies or overnight-intraday gap returns to lower style correlation.
- Signal turnover (28.9) is higher than desired for slow rankings (<10). The 60-day TS_MEAN window approach induces high churn. Consider using a longer decay (e.g., DECAYLINEAR) or lower frequency updates.
- The martin_recency (-3.85) is poor, indicating inconsistent returns across time blocks. Introduce regime-switching logic using USDRUB or Brent trends to conditionally scale factor participation during volatility spikes.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity-ratio component to capture cross-sectional liquidity risk as a primary alpha driver.** — Moving away from pure price momentum towards liquidity-based anomalies (like Amihud) reduces style correlation with existing momentum factors, which is critical for long-term library health.
2. **Replaced TS_MEAN window averaging with a DECAYLINEAR smoother to reduce signal churn.** — DECAYLINEAR assigns more weight to recent information while maintaining a long memory, effectively reducing high-frequency noise that produces unnecessary turnover without sacrificing signal intelligence.
3. **Added a regime-adaptive scaling factor based on the 20-day trend of USDRUB.** — This acts as a systematic gate. By reducing exposure during regimes where USDRUB exhibits high volatility or adverse trends, the factor improves consistency across different macro regimes, aiming to correct poor Martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `46d91edd` | 4 | evolved | +1.5842 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/892fab0c.py
+++ child/46d91edd.py
@@ -1,32 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_RANK, EMA, SHIFT, TS_STD
+from helper import TS_MEAN, REGBETA, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data for momentum and volatility calculations
-    # Using adj_close for momentum as it accounts for dividends and splits
-    close = panel['adj_close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    
-    # 1. Calculate medium-term price momentum (20-day lookback)
-    # Momentum provides the directional alpha component
-    mom = (close / SHIFT(close, 20)) - 1
-    
-    # 2. Calculate volatility scaling using daily High/Low range (Parkinson proxy)
-    # This dampens signals in noisy or volatile regimes to improve consistency
-    range_vol = (high / (low + 1e-12)).rolling(20).mean()
-    vol_dampener = 1.0 / (range_vol + 0.1)
-    
-    # 3. Combine momentum with volatility dampening
-    # This interaction prioritizes trends that emerge in lower-volatility periods
-    factor = mom * vol_dampener
-    
-    # 4. Apply a slow EMA to drive down turnover and enforce persistency
-    # Span=60 ensures the signal remains robust across multi-day regimes
-    # This directly addresses the lineaged signal turnover issues
-    smoothed_factor = EMA(factor, 60)
-    
-    # 5. Return the cross-sectional rank of the smoothed signal
-    # Ranking ensures the factor is usable as a cross-sectional alpha
-    return TS_RANK(smoothed_factor, 30)+    # Unstacking data into wide frames for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
+    beta = REGBETA(ret, mkt_ret, 252)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Amihud Liquidity Proxy: Capture liquidity risk premiums
+    # High value/volume ratio relative to return indicates price impact per unit of volume
+    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(30).mean()
+
+    # 3. Macro Regime Gate: Scale signal by USDRUB trend to handle macro-exposure risk
+    # Reducing exposure when USDRUB trends against the market helps drawdown management
+    usr_trend = (usdrub / usdrub.shift(20)) - 1
+    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(60).mean())
+
+    # 4. Integrate Mechanism: Combine Liquidity Risk with Momentum and Regime Gate
+    # Using DECAYLINEAR for persistence and low turnover
+    raw_signal = resid_ret * amihud * regime_gate
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # 5. Cross-sectional Ranking: Final alpha generation for the beta-neutral book
+    return RANK(smoothed_signal)
```

