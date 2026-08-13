# Factor `5567b1e5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`915e6589`; explore=`cc92a648`; inspirations=`95e5bf42`, `a4bf7b6a`

## Why this mutation
The current factor suffers from high momentum correlation and insufficient microstructure differentiation. By integrating overnight gap returns and Amihud-style liquidity metrics (which capture execution friction), we broaden the mechanism beyond simple momentum, while stabilizing turnover via adaptive smoothing and cross-sectional normalization.

## Insights used
- strategy_mutation
- mechanism_expansion
- signal_refinement

## Concrete changes from the parent
1. **Integrated overnight returns (Open/Close) and liquidity-based microstructure metrics.** — Overnight gaps capture information diffusion patterns distinct from daytime price trends, helping reduce style correlation with saturated momentum anchors.
2. **Applied cross-sectional ZSCORE normalization to the volume component before aggregation.** — Prevents outlier turnover values from skewing the ranking, ensuring the volume-momentum interaction remains robustly cross-sectionally distributed.
3. **Replaced simple turnover ratio with a liquidity-conditioned friction metric.** — Leveraging high/low price data to proxy for microstructure spreads (Amihud/Corwin-Schultz logic) provides a more granular signal of informed vs. uninformed trading than raw turnover alone.

