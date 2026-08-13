# Factor `cf4f8239` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`70e7d9ce`; explore=`d3df829f`; inspirations=`81ec65e2`, `eba40f2d`

## Why this mutation
I am merging the robust liquidity-weighted VWAP pressure mechanism from the high-fitness parent with a new volatility-adjustment component to account for intraday range dynamics. By replacing the static volume scaling with a non-linear turnover transformation and incorporating Parkinson range volatility, I aim to improve sign consistency and reduce signal churn, directly addressing the identified rigid thresholds and harmful autocorrelation.

## Insights used
- Introduce overnight information (Open/Close gap) to complement current VWAP pressure.
- The current mechanism is a price-range trend follower. Explore 'price-volume interplay' by incorporating turnover or vwap-based signals (e.g., vwap-close divergence) to improve beta-residual performance.
- Add a volatility-adjusted component (e.g., dividing by Parkinson range volatility) to the numerator to penalize high-volatility, low-quality moves, improving the Martin ratio and risk-adjusted PnL.

## Concrete changes from the parent
1. **Integrated an intraday price-range volatility adjustment using the Parkinson range estimator (High/Low) to normalize VWAP pressure signals.** — High-volatility regimes often lead to inefficient price discovery; dividing by the Parkinson range penalizes moves that occur in noisy, wide-range sessions, thereby improving the quality of the selected trends.
2. **Replaced linear turnover scaling with a non-linear LOG transformation of relative turnover.** — Linear volume scaling is prone to outlier spikes. Applying log-transformation creates a more robust liquidity filter that suppresses extreme turnover noise without losing the signal's sensitivity to relative trading activity.
3. **Combined intraday VWAP pressure with overnight price gaps (Close_t-1/Open_t - 1).** — Overnight information typically carries different risk premia than intraday flow. Combining these two distinct components broadens the signal's information base, addressing the limitation of focusing solely on intraday price-volume interplay.

