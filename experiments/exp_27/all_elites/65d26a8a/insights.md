# Factor `65d26a8a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e883a301`; explore=`d7fb19ef`; inspirations=`a3f09a09`, `a43503af`

## Why this mutation
The signal was suffering from style convergence and high turnover. I replaced the linear additive structure with a non-linear interaction between volatility-normalized intraday pressure and idiosyncratic return slopes to improve alpha purity, while increasing smoothing to persistent windows to address the turnover penalty.

## Insights used
- turnover_optimization
- mechanism_diversification
- alpha_purity

## Concrete changes from the parent
1. **Replaced linear summation of signals with a multiplicative interaction between intraday microstructure pressure and residual return slopes; specifically used `SLOPE_T` of idiosyncratic returns.** — Multiplicative interactions can amplify strong alignment between microstructure pressure and residual momentum, while suppressing noise; using `SLOPE_T` provides a cleaner measure of return persistence than raw residual returns.
2. **Increased signal smoothing by using a dual-stage `DECAYLINEAR` approach and extending the primary window from 20 to 60 days.** — High turnover (78.4) was significantly penalizing fitness; longer smoothing windows effectively filter out transitory microstructure noise, improving signal persistence.

