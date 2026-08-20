# Фактор `74960cd3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    op = panel['open'].unstack('secid')
    prev_c = SHIFT(panel['close'].unstack('secid'), 1)

    # Idiosyncratic return: beta-residualized to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Overnight gap signal: captures sentiment persistence from previous close to today's open
    overnight_gap = (op / (prev_c + 1e-9)) - 1

    # Amihud liquidity measure: use rolling median to reduce noise in liquidity scaling
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)

    # Reversal anomaly: Combine res_ret with overnight gap (negated for mean-reversion)
    # We prioritize mean-reversion on idiosyncratic trends
    raw_signal = (-res_ret - overnight_gap) * liquidity_scaler

    # Faster smoothing (10-bar EMA) to improve responsiveness and reduce signal decay
    smoothed_alpha = EMA(raw_signal, 10)

    # Final cross-sectional ranking for robust tail-signal book construction
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.7100 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2041 | она же до штрафа за оборот |
| `rank_ic` | +0.0020 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.4317 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1310 | RankICIR на окне допуска |
| `sharpe_val` | -0.5180 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2500 | Calmar там же |
| `mdd_val` | +0.5815 | максимальная просадка там же |
| `b2_sharpe` | -4.0272 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7980 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0139 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1165.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7889 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9966 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `9f51479c`

## Why this mutation
I am synthesizing the high-fitness parent's residual momentum framework with the neglected exploration parent's microstructure sensitivity. By replacing the brittle 230-bar correlation with a liquidity-conditioned, overnight-gap-aware reversal signal, I aim to improve both the information horizon and the turnover efficiency.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow. Replace the 40-bar DECAYLINEAR smoothing with a faster 10-bar EMA to improve responsiveness.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.
- The factor lacks liquidity conditioning. Since liquidity drives valid book entry, incorporate a volume-weighted component or Amihud-style liquidity measure to prioritize stocks where signals are more robustly executable.

## Concrete changes from the parent
1. **Implemented a liquidity-normalized overnight gap and reversal signal.** — Incorporating the overnight gap (open/close) captures structural volatility inherent to the MOEX hourly grid. Normalizing by Amihud liquidity ensures the factor focuses on executable, stable signals, reducing the erratic behavior observed in previous iterations.
2. **Replaced slow DECAYLINEAR smoothing with a faster 10-bar EMA.** — High autocorrelation and slow decay hindered alpha capture in recent regimes. Increasing responsiveness via shorter EMA windows allows the factor to adapt more quickly to intraday mean-reversion anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74960cd3` | 6 | evolved | -2.7100 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `083fe757` | 5 | evolved | +0.2099 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/083fe757.py
+++ child/74960cd3.py
@@ -1,34 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, EMA, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Unstack data into wide format
     adj_c = panel['adj_close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # Calculate beta-residual returns (idiosyncratic momentum)
+    op = panel['open'].unstack('secid')
+    prev_c = SHIFT(panel['close'].unstack('secid'), 1)
+
+    # Idiosyncratic return: beta-residualized to isolate stock-specific alpha
     beta = REGBETA(ret, mkt_ret, 250)
     res_ret = ret - beta.shift(1) * mkt_ret
-    
-    # Amihud liquidity measure: absolute return / ruble value
-    # Smaller Amihud means more liquid, so we use inverse for scaling
-    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
+
+    # Overnight gap signal: captures sentiment persistence from previous close to today's open
+    overnight_gap = (op / (prev_c + 1e-9)) - 1
+
+    # Amihud liquidity measure: use rolling median to reduce noise in liquidity scaling
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
     liquidity_scaler = 1.0 / (amihud + 1e-9)
-    
-    # Parkinson Volatility to normalize momentum intensity
-    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
-    
-    # Momentum: 20-bar idiosyncratic trend, liquidity and volatility scaled
-    momentum = EMA(res_ret, 20) * vol_scaler * liquidity_scaler
-    
-    # Smoothed signal using DECAYLINEAR(40) to balance turnover and signal persistence
-    smoothed_alpha = DECAYLINEAR(momentum, 40)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+
+    # Reversal anomaly: Combine res_ret with overnight gap (negated for mean-reversion)
+    # We prioritize mean-reversion on idiosyncratic trends
+    raw_signal = (-res_ret - overnight_gap) * liquidity_scaler
+
+    # Faster smoothing (10-bar EMA) to improve responsiveness and reduce signal decay
+    smoothed_alpha = EMA(raw_signal, 10)
+
+    # Final cross-sectional ranking for robust tail-signal book construction
     return ZSCORE(smoothed_alpha)
```

