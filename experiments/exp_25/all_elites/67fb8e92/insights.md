# Factor `67fb8e92` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`87768ae8`; explore=`3950e125`; inspirations=`8253c0c7`, `8a49ffde`

## Why this mutation
I am combining the robust VWAP-pressure mechanism from Parent 1 with a more stable, decay-dampened liquidity filter and a macro-conditioning signal to address the high turnover and noise issues seen in Parent 2. The strategy aims to improve signal persistence and beta-residual predictive power while staying within the long-only constraints.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (90.2). Increase DECAYLINEAR to 40-60 bars to capture persistent microstructure trends and reduce costs.
- [mechanism_expansion][beneficial][medium]: Current price-pressure (C-VWAP) is a strong candidate for a lead-lag mechanism by interacting it with LAGGED market returns, improving beta-residual predictive power.

## Concrete changes from the parent
1. **Increased signal smoothing window (DECAYLINEAR) from 10 to 60 bars to stabilize the signal and reduce portfolio turnover.** — High turnover (90.2) in Parent 2 significantly eroded fitness due to the 0.0025 turnover regularizer. Increasing the smoothing window forces the alpha to capture longer-term microstructure trends, which are more persistent and cost-effective to trade under T+1 constraints.
2. **Added a lead-lag interaction by multiplying the microstructure pressure signal with the 5-day lagged market return.** — The lead-lag interaction with market returns introduces beta-residual predictive power, helping the signal adapt to market-wide liquidity shocks and improving the alignment with the beta-neutral book B2.

