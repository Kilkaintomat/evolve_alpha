# Factor `7095635a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5674f80f`; explore=`e1cb71b4`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
I am introducing a liquidity-beta component to the momentum signal to differentiate from pure momentum, while simultaneously refining the regime filter by using a more responsive binary trend sign to improve Martin recency and reduce signal noise. By shortening the Corwin-Schultz window to 10 days, I am making the microstructure friction signal more reactive, which should improve alpha capture in the current market regime.

## Insights used
- [strategy_mutation][beneficial][medium]: The combination of trend consistency and momentum is effective (low style_max_corr 0.08). Introduce a liquidity-beta component to further differentiate from pure momentum.
- [regime_filter][beneficial][high]: The tanh(mkt_z) regime mask in step 5 is highly impactful but potentially too binary during market transitions. Evidence: good IC_tstat (3.31) but weak Martin_recency (-4.211).
- [liquidity_microstructure][rigid][medium]: The Corwin-Schultz proxy uses a 20-bar rolling mean of daily HL_ratio. This is too slow for microstructure. Suggest using a shorter, more reactive window to improve signal alpha.

## Concrete changes from the parent
1. **Replaced the 20-day Corwin-Schultz mean with a 10-day window and added a liquidity-beta interaction term to the momentum signal.** — Shortening the window increases reactivity to microstructure friction changes, while the liquidity-beta interaction helps distinguish between high-alpha momentum and high-beta junk.
2. **Modified the regime mask from a tanh-scaled Z-score to a sign-based market trend momentum filter.** — Switching to a binary sign-based momentum filter makes the regime mask more robust during market transitions, which should improve the Martin recency ratio by avoiding false signal signals during choppy, non-trending regimes.

