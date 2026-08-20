# Factor `3846b6ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1b7b9636`; explore=`2f211336`; inspirations=`197ef987`, `2ae9d9e2`

## Why this mutation
This model addresses the high style correlation and heavy momentum reliance of the parent by introducing a volatility-term-structure-adjusted residual trend and incorporating microstructure friction via a Corwin-Schultz spread proxy. The smoothing window is increased to 20 to directly combat the high factor autocorrelation and turnover costs observed in the parent.

## Insights used
- turnover_optimization
- style_diversification
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced simple Parkinson volatility with a volatility-term-structure proxy using EMA ratios; specifically, the ratio of 10-day to 40-day Parkinson range.** — This captures regime shifts more effectively than a raw vol-proxy, helping address the martin_recency consistency issues by identifying periods of expanding vs. contracting uncertainty.
2. **Integrated a Corwin-Schultz-like spread proxy based on daily high/low ratios; specifically, log(high/low) smoothed over 20 days.** — This adds a microstructure perspective independent of past returns, lowering the style_max_corr by diversifying the alpha sources away from pure momentum.
3. **Increased the final DECAYLINEAR smoothing window from 12 to 20 bars.** — This directly targets the high factor_autocorr_raw (0.979) by encouraging a more persistent, lower-turnover signal that avoids burning capital on transient microstructure noise.

