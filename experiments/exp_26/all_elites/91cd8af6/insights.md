# Factor `91cd8af6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af452b3f`; explore=`27ea3e8d`; inspirations=`f2c5f967`, `e21a63bf`

## Why this mutation
The mutation addresses the high turnover and instability by replacing raw volatility scaling with non-linear RANK-based normalization and incorporating an Amihud-inspired liquidity proxy to refine the conviction mechanism. This hybrid approach preserves the effective regime-gating while improving signal robustness against noise.

## Insights used
- Signal turnover at 53.9 is extremely high, causing a 0.135 penalty. The EMA(60) isn't slowing the signal enough. Mutation should increase the EMA window or use a slower decay function.
- Parkinson volatility scaling (20-day) is linear. Market impact often requires non-linear scaling. Consider using a RANK or ZSCORE of the volatility before applying it to the signal.
- The factor relies on raw price-volume correlation (conviction). Adding an Amihud liquidity interaction or Corwin-Schultz spread would diversify the mechanism beyond momentum/reversal-style signals.

## Concrete changes from the parent
1. **Replaced linear Parkinson volatility scaling with a non-linear RANK transformation.** — Linear scaling by volatility often over-amplifies noise in low-volatility regimes; applying a RANK transformation normalizes the impact and makes the signal more robust to outliers, which is a transferable pattern for regime-consistent alpha.
2. **Integrated an Amihud liquidity proxy (absolute return / value) into the conviction pipeline.** — Adding a liquidity-based component diversifies the alpha mechanism beyond simple price-volume correlation, helping the model capture microstructure frictions more accurately and reducing sensitivity to momentum-only regimes.
3. **Increased the primary smoothing window from 60 to 90 days with DECAYLINEAR.** — The high signal turnover penalty (0.135) suggests the factor reacts too quickly to noise; extending the smoothing window and using a linear-decay weight improves persistence and reduces churn.

