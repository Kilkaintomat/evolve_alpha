# Factor `b56aacfe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`c2c04350`; inspirations=`a85a3af2`, `c2d51213`

## Why this mutation
The mutation shifts from high-turnover long-term price-volume correlations toward a more stable liquidity-based mechanism. By replacing the noisy 230-day correlation with a 20-day VWAP-close divergence and incorporating a liquidity-weighted rank, we aim to capture better beta-neutral alpha while reducing turnover regularizer impact.

## Insights used
- [mechanism_design][harmful][high]
- [new_mechanism][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced high-latency long-term correlation with a 20-day VWAP-close divergence ratio.** — Long-term windows (230-day) in the parent were found to be noise-heavy and contributed to excessive signal turnover; shifting to 20-day windows aligns better with the 14.5-bar information decay horizon.
2. **Integrated an Amihud-style liquidity metric by normalizing price returns by trading value.** — Microstructure frictions are better captured by value-weighted returns than raw price movements; this reduces reliance on noisy raw price ranking and improves Beta-Neutral book stability.

