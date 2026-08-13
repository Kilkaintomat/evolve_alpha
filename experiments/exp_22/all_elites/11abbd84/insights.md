# Factor `11abbd84` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a3b654bd`; explore=`ea34bd0e`; inspirations=`c1e1f625`, `61d23862`

## Why this mutation
I am combining the microstructure pressure insights from Parent 2 with a macro-regime conditioning multiplier and cross-sectional RANK to improve signal directionality and consistency. This approach addresses the high turnover of Parent 1 while introducing structural adaptive mechanisms to improve RankIC and consistency across regimes.

## Insights used
- Introduce intraday microstructure features like VWAP vs Close deviations or high-low range volatility (Parkinson) to replace simple price-change signals, aiming to lower style_max_corr and improve RankIC.
- Multiply the raw_signal by the sign of the 20-day trend of USDRUB or brent to adapt to regimes and improve IC consistency.
- Add a cross-sectional RANK or ZSCORE to the final output to enforce better dispersion across the 50-stock universe.

## Concrete changes from the parent
1. **Implemented a microstructure pressure signal (VWAP/Close deviation) conditioned by a 20-day macro-trend multiplier (USDRUB).** — This targets the low martin_recency observed in parent programs by making the signal regime-aware, ensuring the direction of the factor aligns with persistent macro-trends, which reduces noise in beta-residual returns.
2. **Applied cross-sectional RANK to the final output vector.** — By forcing the signal into a uniform cross-sectional distribution, we improve dispersion across the 50-stock universe and counteract the tendency for raw signals to cluster, which is essential for consistent RankIC.

