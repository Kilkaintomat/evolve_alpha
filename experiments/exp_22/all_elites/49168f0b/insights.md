# Factor `49168f0b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c021bc42`; explore=`9f790892`; inspirations=`d6dca84c`, `0cdffd80`

## Why this mutation
The existing factor relies heavily on standard momentum and gap reversal, resulting in high style correlation and excessive turnover. I am introducing a novel mechanism that combines Amihud illiquidity (a microstructure-based signal) with trend R-squared to filter for high-quality price paths, explicitly addressing the style-cloning issue and turnover-regularized fitness.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation is high (0.896) due to standard momentum and gap reversal usage. The mechanism is a clone of standard momentum/reversal families. Introduce non-linear microstructure features like Amihud illiquidity or Corwin-Schultz spreads.
- [policy_bias][beneficial][low]: Liquidity usage via INDNEUTRALIZE is effective for coverage, but the factor relies heavily on simple momentum. Supplement with path quality metrics like trend R-squared to filter out noisy price action.

## Concrete changes from the parent
1. **Introduced Amihud illiquidity as a primary microstructure signal to replace or augment simple price momentum; calculated as absolute return relative to dollar volume.** — Microstructure-based signals like Amihud illiquidity capture the cost of trading and institutional execution patterns, providing a source of alpha that is distinct from momentum and less susceptible to the standard momentum-style crowding.
2. **Integrated an R-squared trend quality filter to dampen signals in assets with noisy or erratic price behavior.** — Path quality metrics filter out 'junk' price action, ensuring that momentum or reversal signals are only prioritized when they are supported by a consistent trend, improving the robustness of long-only strategies.

