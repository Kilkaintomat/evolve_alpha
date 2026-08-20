# Factor `78c2e0d0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`03562906`; inspirations=`17228ac6`, `080410b2`

## Why this mutation
Used Parent 2 as a base to introduce a more robust liquidity-volatility interplay, replacing the rigid 60-day volatility dampener with a liquidity-aware Parkinson estimator. Incorporated a trend consensus filter to prevent momentum signals from activating during periods of market chop, directly addressing the negative Martin ratio.

## Insights used
- The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- Current Martin ratio (-3.173) is poor. Add a 'trend consensus' filter (e.g., TS_SUM(SIGN(ret), 20)) to ensure the momentum component aligns with wider market breadth before taking positions.
- Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.

## Concrete changes from the parent
1. **Replaced simple rolling Parkinson range with a decay-weighted exponential volatility estimator.** — Decay-weighting captures recent idiosyncratic risk shifts more effectively than a simple mean; this improves the model's ability to dampen signals before high-volatility events, protecting the MDD.
2. **Introduced a trend consensus mask based on 20-day price direction consistency.** — Filtering for momentum signals that persist across the broader market cross-section ensures that individual name momentum is backed by healthy market breadth, reducing false triggers and improving the Martin ratio.
3. **Reduced final rank smoothing window from 5 to 3.** — Shortening the EMA window improves signal freshness, which allows the factor to catch regime turns faster, essential for maintaining competitiveness in the beta-neutral book.

