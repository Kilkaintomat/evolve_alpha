# Factor `ba181412` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d491f6d2`; explore=`6b40ef92`; inspirations=`8ee0e312`, `aaa4e0bd`

## Why this mutation
The current factor suffers from high turnover and sensitivity to ZSCORE outliers, which limits its fitness despite its unique style profile. I am introducing quantile-normalization to stabilize the ranking, residualizing the momentum component to sharpen alpha, and expanding the smoothing window to 252 days to improve persistence and reduce churn.

## Insights used
- High turnover (37.7) penalizes fitness. Factor autocorrelation is 0.86, missing the 0.9 target. Increase the EMA window in the final synthesis stage from 120 to 252 to improve stability.
- The current mom_weighted uses a simple 60-day return. Introduce a residualized momentum component by subtracting the market return dependency (REGBETA) to isolate stock-specific alpha.
- The factor relies on ZSCORE, which can be sensitive to outliers. Use QUANTILE-normalized ranking (or SCALE) to handle cross-sectional distribution fat tails more effectively.

## Concrete changes from the parent
1. **Generalize signal normalization by replacing ZSCORE with RANK to improve outlier robustness in cross-sectional distributions.** — ZSCORE assumes a Gaussian distribution which prices rarely satisfy, leading to outlier-driven ranking instability. RANK ensures a uniform cross-sectional distribution, reducing sensitivity to extreme moves.
2. **Residualize the momentum component using REGBETA against market returns; specifically, compute momentum as (c/c.shift(60)-1) - (beta * mkt_ret).** — Simple price-based momentum is prone to market-wide beta exposure; residualizing isolates idiosyncratic price strength, which is more predictive of durable alpha.
3. **Increase EMA persistence window from 120 to 252 bars for the final signal synthesis.** — A longer smoothing window reduces the churn of the signal, directly targeting the high turnover penalty observed in the current lineage.

