# Factor `1bc57a7d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`896bf3b1`; explore=`64d429af`; inspirations=`25e6b831`, `ae10a3b0`

## Why this mutation
This evolution refines the microstructure signal by incorporating a more robust liquidity measure (Amihud) to capture price impact, while simultaneously stabilizing the ranking mechanism to lower turnover. By replacing the noisy lead-lag term with a calendar-aware dividend anticipation signal, we improve signal quality and diversify the alpha sources beyond purely price-volume dynamics.

## Insights used
- strategy_mutation
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-frequency lead-lag component with a dividend-anticipation seasonal signal; specifically, used a 252-day trailing dividend yield ranking to introduce calendar bias.** — The previous lead-lag term was a source of high-frequency noise that penalized turnover. Dividend yield provides a structurally persistent, slower-moving signal that complements momentum and microstructure, improving RankICIR stability.
2. **Switched from simple VWAP-close divergence to an Amihud-based liquidity-adjusted signal; specifically, computed Amihud as |ret| / value, scaled by relative volume.** — Amihud measures price impact per ruble of volume, which is a more robust indicator of institutional conviction than raw VWAP divergence, leading to better signal-to-noise ratios in the cross-section.
3. **Increased the primary decay window to 180 bars and replaced the high-churn interaction terms with a more stable, smoothed composite.** — Existing turnover was too high (191.2). Extending the decay window penalizes high-frequency noise and forces the ranking to favor more persistent, long-term alpha, which is critical given the costs of trading.

