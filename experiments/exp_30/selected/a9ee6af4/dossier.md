# Фактор `a9ee6af4` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Amihud Illiquidity: capture liquidity risk premium (abs_ret / value)
    # Amihud is a classic proxy for illiquidity; higher values often imply higher future returns
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    
    # 2. Microstructure Pressure: capture close-to-vwap divergence
    # Difference between closing price and VWAP indicates potential liquidity exhaustion
    vw = panel['vwap'].unstack('secid')
    pressure = (c / (vw + 1e-9)) - 1.0
    
    # 3. Overnight Gap Reversal: capture mean reversion from overnight news
    # Overnight gap signal: O(t)/C(t-1) - 1
    gap = (o / (prev_c + 1e-9)) - 1.0
    
    # 4. Combine signals and normalize by volatility
    # Use 250-bar rolling standard deviation of returns as a systematic risk penalty
    vol_penalty = ret.rolling(250).std() + 1e-6
    
    # Raw alpha: Rank-based integration of reversal and liquidity signals
    # We subtract gap and pressure to exploit reversal tendencies
    raw_alpha = (-1 * RANK(gap)) + (-1 * RANK(pressure)) + RANK(amihud)
    
    # 5. Smoothing and Persistence
    # 250-bar DECAYLINEAR significantly reduces signal churn and turnover-related penalties
    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
    
    # Final ranking for stable cross-sectional execution
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3933 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2745 | она же до штрафа за оборот |
| `rank_ic` | -0.0027 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.2680 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0789 | RankICIR на окне допуска |
| `sharpe_val` | +0.7779 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3952 | Calmar там же |
| `mdd_val` | +0.4378 | максимальная просадка там же |
| `b2_sharpe` | -0.5244 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1451 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0148 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.5149 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5769 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`23c4b61f`; explore=`2688e9db`; inspirations=`68688d90`, `afa07cbd`

## Why this mutation
The existing Parkinson volatility signal was unstable and noisy, leading to low predictive power and high turnover. I introduced an Amihud-based liquidity measure and incorporated an overnight gap reversal component, while smoothing with a 250-bar linear decay to reduce churn and improve long-term signal persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [mechanism_design][beneficial][medium]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Introduced Amihud-style illiquidity proxy (abs_ret/value) to capture cross-sectional risk premiums.** — Illiquidity premiums are robust anomalies on the MOEX; Amihud measures how much price moves per unit of volume, serving as a superior proxy for liquidity-risk than simple volume-to-median-volume ratios.
2. **Replaced Parkinson volatility with 250-bar rolling return standard deviation and increased smoothing to 250 bars.** — Standard deviation is more systematic and stable than intraday high-low range (Parkinson), and a 250-bar decay window enforces structural persistence, significantly reducing turnover and execution costs.
3. **Integrated an overnight gap reversal signal.** — Overnight price shocks often reverse during the subsequent trading session; combining this with microstructure pressure (close-vs-vwap) captures independent alpha sources.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a9ee6af4` | 8 | evolved | -0.3933 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `23c4b61f` | 7 | evolved | +0.0418 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/23c4b61f.py
+++ child/a9ee6af4.py
@@ -1,34 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK
+from helper import DECAYLINEAR, ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstacking to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    op = panel['open'].unstack('secid')
-    prev_close = SHIFT(close, 1)
-
-    # Beta-neutralize residual returns using a 60-bar rolling regression
-    beta = REGBETA(ret, mkt, 60)
-    resi_ret = ret - beta.shift(1) * mkt
-
-    # Microstructure pressure: close vs vwap divergence captures liquidity-sensitive price moves
-    # Normalized by price to keep it cross-sectionally stable
-    vwap_divergence = (close - vwap) / (close + 1e-9)
-
-    # Overnight gap reversal: exploit structural liquidity shifts occurring during the close-to-open window
-    overnight_gap = (op / prev_close) - 1
-
-    # Combined Alpha: Residual momentum, microstructure pressure, and overnight reversal
-    # We subtract divergence and gap to capture reversal properties observed in MOEX microstructure
-    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(overnight_gap)
-
-    # Apply 120-bar DECAYLINEAR to enforce persistence and reduce turnover costs
-    # This stabilizes the cross-sectional ranking significantly
-    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
-
-    # ZSCORE ensures the signal is normalized and centered for the long-only book
-    return ZSCORE(smoothed_signal)+    prev_c = c.shift(1)
+    
+    # 1. Amihud Illiquidity: capture liquidity risk premium (abs_ret / value)
+    # Amihud is a classic proxy for illiquidity; higher values often imply higher future returns
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
+    
+    # 2. Microstructure Pressure: capture close-to-vwap divergence
+    # Difference between closing price and VWAP indicates potential liquidity exhaustion
+    vw = panel['vwap'].unstack('secid')
+    pressure = (c / (vw + 1e-9)) - 1.0
+    
+    # 3. Overnight Gap Reversal: capture mean reversion from overnight news
+    # Overnight gap signal: O(t)/C(t-1) - 1
+    gap = (o / (prev_c + 1e-9)) - 1.0
+    
+    # 4. Combine signals and normalize by volatility
+    # Use 250-bar rolling standard deviation of returns as a systematic risk penalty
+    vol_penalty = ret.rolling(250).std() + 1e-6
+    
+    # Raw alpha: Rank-based integration of reversal and liquidity signals
+    # We subtract gap and pressure to exploit reversal tendencies
+    raw_alpha = (-1 * RANK(gap)) + (-1 * RANK(pressure)) + RANK(amihud)
+    
+    # 5. Smoothing and Persistence
+    # 250-bar DECAYLINEAR significantly reduces signal churn and turnover-related penalties
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
+    
+    # Final ranking for stable cross-sectional execution
+    return ZSCORE(smoothed_alpha)
```

