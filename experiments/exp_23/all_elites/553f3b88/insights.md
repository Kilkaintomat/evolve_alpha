# Factor `553f3b88` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`72ecccde`; explore=`b494b428`; inspirations=`7163e5d4`, `7e1614de`

## Why this mutation
I am introducing a regime-aware microstructure signal by combining a Corwin-Schultz spread proxy (high/low ratios) to capture liquidity frictions, interacted with a macro-tilted Brent oil price momentum. This replaces the brittle static Amihud proxy and over-smoothed VWAP components to improve rank discrimination while using a shorter EMA to regain information decay speed.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.978) and signal_turnover_ann (16.0) exceed the 10x target. The EMA(40) is too slow; reduce smoothing window to improve RankIC capture while monitoring turnover penalty.
- [strategy_mutation][beneficial][medium]: The vwap_pressure component is currently linear. Introduce a non-linear scaling (SIGNEDPOWER) to better discriminate between moderate intraday drift and extreme institutional supply/demand shocks.
- [strategy_mutation][neutral][medium]: Consider swapping for Corwin-Schultz spread estimates (high/low price ratios) to capture microstructure frictions more directly.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread estimation proxy as a liquidity friction metric.** — Corwin-Schultz price ratios (high/low) are more structurally robust than absolute return/volume ratios (Amihud) for identifying institutional friction, leading to more stable liquidity signals.
2. **Introduced SIGNEDPOWER scaling to the VWAP pressure signal.** — Non-linear power scaling better discriminates between minor intraday noise and impactful institutional supply/demand imbalances, enhancing rank differentiation.
3. **Reduced EMA smoothing window to 25 and added Brent-momentum regime conditioning.** — Shortening the EMA increases information decay speed to capture current signals before they expire, while Brent momentum provides context-aware alpha filtering.

