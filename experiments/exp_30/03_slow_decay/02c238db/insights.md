# Factor `02c238db` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9160d41e`; explore=`0a53e439`; inspirations=`62137944`, `2ac23c54`

## Why this mutation
The original model suffered from high turnover and reliance on simple price direction counts, which are style-crowded and poorly performing. I am replacing the binary price count with a volume-weighted liquidity pressure signal that incorporates market-residual returns, smoothing the path with DECAYLINEAR to lower rank volatility and transaction costs.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Replace binary price-direction count with intraday liquidity anomalies using 'turnover' or 'vwap' deviations, which are less explored than price-momentum variants.
- Include 'value' or 'volume' in the signal calculation (e.g., volume-weighted price change) to account for liquidity-based microstructure frictions instead of pure price counts.

## Concrete changes from the parent
1. **Replaced binary price count mechanism with a volume-weighted liquidity divergence signal.** — Binary price counts are noisy and style-crowded. Volume-weighted divergence (VWAP vs Close) captures microstructure friction directly, providing a cleaner signal for idiosyncratic price pressure.
2. **Increased signal smoothing window using DECAYLINEAR(120).** — Short EMA windows cause high churn and excess turnover penalties. A 120-bar decay window enforces persistence, stabilizes the rank path, and reduces the turnover regularizer penalty.
3. **Incorporated beta-neutral residual returns for cross-sectional idiosyncratic alpha.** — Residual returns ensure the signal focuses on stock-specific performance rather than market-wide momentum, aligning better with the target beta-residual forward return.

