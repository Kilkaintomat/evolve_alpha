# Factor `3d70a220` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cf3b6caa`; explore=`57160801`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am combining the microstructure-based reversal logic with an improved smoothing decay and liquidity-conditioning via turnover ratios to address the high turnover and style-cloning issues. By replacing the simple EMA with a longer, liquidity-conditioned memory, I expect to improve signal persistence and reduce the turnover regularizer penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [alpha_decay_adjustment][harmful][high]

## Concrete changes from the parent
1. **Replaced the short 20-bar EMA with a 60-bar DECAYLINEAR smoothing to enhance signal persistence and reduce execution churn.** — Extending the decay window improves the information horizon and reduces turnover, which is critical since the previous signal suffered from high turnover and excessive sensitivity to intraday noise.
2. **Integrated an Amihud-style liquidity weight (return / value) to condition the reversal signal.** — Conditioning the reversal signal by liquidity helps differentiate it from pure volatility-based factors, reducing style correlation and potentially improving the quality of the reversal signal in less liquid names.

