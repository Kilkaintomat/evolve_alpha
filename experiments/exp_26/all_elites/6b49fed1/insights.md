# Factor `6b49fed1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2238f0cc`; explore=`5f5de88a`; inspirations=`efd33ac7`, `735c735f`

## Why this mutation
I have combined the price-volume correlation mechanism from parent 1 with a more stable, liquidity-adjusted microstructure component to improve signal persistence and reduce turnover. By introducing a decay-linear smoothing and Z-scoring the volume component, I am addressing the high turnover and noise issues observed in the lineage while maintaining the core predictive alpha structure.

## Insights used
- Current signal turnover (54.7) is high, leading to excessive turnover tax. Increase the TS_CORR window from 20 to 60+ to slow down the signal and improve stability.
- The current factor uses basic log-ratio for volume. Replace with a Z-scored volume transform to neutralize scale effects across stocks with different liquidity profiles.
- Apply a decay-linear smoothing to the final factor to improve information persistence.

## Concrete changes from the parent
1. **Increased the primary interaction window from 20 to 60 bars.** — Extending the window length reduces the frequency of signal spikes and lowers signal turnover, which is critical for reducing the turnover tax identified in the lineage.
2. **Replaced log-ratio volume with a Z-scored relative volume measure.** — Z-scoring normalizes the volume intensity across the cross-section, preventing high-liquidity stocks from dominating the signal and stabilizing the factor's distribution.
3. **Added a final DECAYLINEAR smoothing pass to the composite signal.** — Decay smoothing enforces temporal persistence in the signal, helping to filter out transient noise and improving the information horizon of the alpha.

