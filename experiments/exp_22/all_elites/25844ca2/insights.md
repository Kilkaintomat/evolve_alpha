# Factor `25844ca2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`8b47d55f`; inspirations=`87ae893c`, `ba8ab848`

## Why this mutation
I am addressing high turnover and inconsistent returns by replacing the aggressive raw ranking with a more stable, decay-linear smoothed composite signal and introducing an Amihud-based liquidity factor to capture microstructure friction. This balances responsiveness with the persistence needed to lower turnover regularizer costs.

## Insights used
- Factor is overly stable (autocorr 0.997). The DECAYLINEAR(60) window is too slow for the alpha, causing high style correlation and limiting signal agility. Reduce smoothing to increase RankIC responsiveness.
- The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- The current mechanism blends overnight gap, momentum, and volatility. To reduce style_max_corr (0.634) and improve fitness, introduce a microstructure component like the Corwin-Schultz spread to capture liquidity-risk premia.

## Concrete changes from the parent
1. **Introduced a Corwin-Schultz microstructure spread component to capture liquidity-risk premia and refine cross-sectional ranking.** — Adding a liquidity-based factor helps diversify the alpha sources beyond momentum and volatility, which directly addresses the high style correlation and improves the signal's information content.
2. **Implemented a DECAYLINEAR smoothing mechanism on the final composite factor with a moderate 40-bar window.** — This replaces the overly responsive or static approaches, providing a buffer against turnover-inducing noise while maintaining enough agility to track regime shifts.
3. **Replaced aggressive non-linear volatility scaling with a balanced inverse-vol-term-structure dampener.** — This makes the factor more robust by avoiding extreme signal saturation during volatile regimes, preventing the 'collapse' of the rank ordering during market stress.

