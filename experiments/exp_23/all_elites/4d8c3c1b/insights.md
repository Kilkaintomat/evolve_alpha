# Factor `4d8c3c1b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7ca59a4`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
I am introducing an Amihud liquidity-beta interaction to diversify the mechanism away from pure momentum and implementing dynamic percentile-based thresholding for the liquidity gate to improve regime adaptation. These changes directly address the identified high style correlation and the need for more robust alpha during changing liquidity regimes.

## Insights used
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced static liquidity sigmoid gate with a dynamic threshold based on the 252-day trailing percentile of the relative Amihud measure.** — Static thresholds fail when market-wide liquidity conditions shift. By using a relative percentile, the gate automatically adapts to the prevailing market environment, ensuring consistent signal quality regardless of overall volatility.
2. **Integrated an Amihud liquidity-beta interaction term into the raw alpha construction.** — This interaction captures the risk premium associated with liquidity shocks, effectively differentiating the strategy from simple momentum clones and improving the information content of the signal in thin markets.

