# Factor `0cf839ea` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`86cfbbc4`; explore=`ff08e68d`; inspirations=`573354cd`, `96cf0863`

## Why this mutation
I am combining the microstructure pressure signal with trend-following market context and increasing the smoothing window to manage turnover. This structure preserves the alpha-generating mechanism of microstructure divergence while addressing the excessive turnover penalty which has been the primary driver of poor fitness in lineage.

## Insights used
- The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- The RankICIR (0.012) is very low. Introduce a regime-switching bias by multiplying the signal by the sign of the 20-day moving average of IMOEX returns to align with the market trend.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 80 bars.** — High turnover metrics in lineage indicate that the signal is currently too noisy for the cost-heavy long-only harness; increasing the decay horizon directly reduces churn and the turnover penalty.
2. **Introduced a regime-switching multiplier based on the 20-day moving average of IMOEX returns.** — Multiplying the signal by the sign of the market trend aligns the alpha generation with the prevailing regime, which helps improve RankIC and directional consistency.

