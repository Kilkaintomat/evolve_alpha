# Factor `19fc8e7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d5fe04cf`; explore=`53f65a9c`; inspirations=`8c375afa`, `2e2bb80a`

## Why this mutation
The existing momentum-based mechanism exhibits excessive stickiness and high turnover. By incorporating volume-price correlation as a measure of institutional flow and normalizing with Parkinson volatility, we refine the signal capture while reducing autocorrelation through a sharper 15-day decay window.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_decay

## Concrete changes from the parent
1. **Introduced a non-linear institutional flow signal using correlation between returns and volume, amplified by abnormal volume levels.** — Institutional rebalancing often manifests before price trends solidify; by combining flow with volume intensity, we capture liquidity-driven frictions not apparent in price-only momentum.
2. **Replaced standard return volatility scaling with Parkinson range volatility.** — Parkinson volatility uses high and low prices to capture intraday noise more robustly than close-to-close returns, providing a more stable denominator for alpha normalization.
3. **Reduced the DECAYLINEAR window from 30 to 15 bars.** — Shortening the decay window increases the signal's responsiveness to recent microstructure events, directly addressing the high autocorrelation observed in the parent program.

