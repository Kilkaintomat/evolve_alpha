# Factor `182c05bd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5b5f76b2`; explore=`9879e883`; inspirations=`2b706ae9`, `128be94a`

## Why this mutation
I am combining the robust microstructure pressure mechanism with a new liquidity-regime filter to improve signal consistency. By replacing the static weighting with a liquidity-aware dampener and lengthening the decay window, I aim to reduce unnecessary turnover while maintaining high-alpha capture.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_refinement]

## Concrete changes from the parent
1. **Increased signal decay duration and added liquidity-regime conditioning.** — Increasing the DECAYLINEAR window from 15 to 45 reduces high-frequency signal turnover, while multiplying by a liquidity-gated trend filter makes the signal more robust to noisy market regimes.
2. **Integrated Parkinson volatility range as a dynamic scaling factor.** — Parkinson volatility captures intraday range dynamics more efficiently than closing-price standard deviation, which improves signal stability during high-volatility regimes.

