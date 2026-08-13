# Factor `12832c45` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`df835657`; explore=`8c3a7f3d`; inspirations=`06d3619c`, `61bac0fa`

## Why this mutation
This hybrid approach combines the structural momentum strength (IMAX) with a new liquidity-conditioned reversal mechanism to address the previously high turnover and style correlation issues. By replacing symmetric standard deviation with Parkinson range volatility and adding a cross-sectional lead-lag term, the new factor targets better residual performance and lower drawdowns.

## Insights used
- turnover_optimization: Turnover is excessive (signal_turnover_ann=56, turnover_reg=0.14). The DECAYLINEAR(..., 10) on the final rank is too short. Increase decay window to 20-30 to stabilize ranking and reduce churn.
- style_diversification: Style correlation is 0.634. The current factor mixes microstructure (pressure) and trend. Shift focus to liquidity-conditioned reversal using Amihud ratio (value/volume) instead of simple close/vwap.
- risk_management: Vol-normalization uses 20-day std. The martin_recency is poor (-5.14). Introduce a downside-vol component (Parkinson range) instead of standard deviation to emphasize tail risk over symmetric volatility.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 10 to 25 to reduce signal turnover.** — Increasing the decay window stabilizes the cross-sectional ranking and significantly lowers transaction costs, addressing excessive turnover observed in the parent.
2. **Replaced standard deviation with Parkinson Range Volatility (high/low) as the normalization factor.** — Parkinson range volatility is more robust to intraday tail risk and captures volatility regimes better than symmetric standard deviation, improving recency-weighted metrics.
3. **Introduced a liquidity-conditioned reversal term based on the Amihud ratio (turnover/value-volume).** — This diversifies the factor away from pure price-momentum, adding a microstructure-based anomaly that better captures cross-sectional performance variations.

