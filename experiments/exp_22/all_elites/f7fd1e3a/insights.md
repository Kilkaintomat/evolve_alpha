# Factor `f7fd1e3a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ae30a5f4`; explore=`76c21ba3`; inspirations=`2637fe20`, `900f0de6`

## Why this mutation
Replaced the brittle 5-day SMA mean-reversion mechanism with a robust, beta-neutralized, volatility-scaled momentum-reversal hybrid. This shift uses Parkinson range volatility to normalize price action and incorporates a macro-conditioned trend signal to improve consistency against the T+2 residual return target.

## Insights used
- The current 5-bar Mean Reversion factor has a high turnover (166.8) and low RankIC (0.0083). Replace 5-day SMA with a longer window or volatility-adjusted price gap to reduce churn and improve persistence.
- The negative B2 Sharpe (-0.432) suggests the signal fails when beta is neutral. Integrate a beta-residualized component by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret to align with the fitness target.
- Leverage path quality metrics like Parkinson range volatility (high/low) instead of simple SMA. This provides a structural reason for return drift linked to volatility regimes.

## Concrete changes from the parent
1. **Implemented beta-residualized returns to align the signal with the T+2 performance metric; specifically using REGBETA(ret, mkt_ret, 250) to isolate idiosyncratic alpha.** — The previous signal was unconstrained by market beta, leading to poor residual performance; beta-residualization forces the factor to exploit stock-specific skill as required by the grading metric.
2. **Replaced short-window SMA with a Parkinson-volatility normalized price-trend signal; specifically using log(High/Low) to quantify regime-based volatility.** — Simple price ratios are noisy and lack structural justification; normalizing by Parkinson volatility captures institutional accumulation/distribution patterns better, reducing churn.
3. **Added a 40-day EMA temporal smoothing layer to the composite alpha ranking.** — Aggressive turnover was the main fitness drain in the original factor; smoothing stabilizes the rank series, lowering the turnover regularizer penalty.

