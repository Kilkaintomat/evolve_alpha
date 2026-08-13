# Factor `785dd1e3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`99d3fc93`; explore=`b105833e`; inspirations=`598c0f6a`, `1e0f8db3`

## Why this mutation
The previous attempt at a low-frequency macro-regime signal failed due to extreme noise and decoupling from intraday price dynamics. This mutation shifts the mechanism to a high-frequency lead-lag structure, using intraday gap reversals conditioned on liquidity-adjusted volume-price efficiency to capture short-term microstructure alpha.

## Insights used
- The factor lacks liquidity-related microstructure logic. Introduce Amihud illiquidity or Corwin-Schultz spread estimation to penalize names with high transaction costs, improving fitness beyond purely price-based residuals.
- The RankICIR (0.006) is near zero, indicating no predictive edge. Introduce a 'lead-lag' mechanism using lagged IMOEX returns interacted with individual stock betas to capture cross-sectional information diffusion.
- The current wick-based signal is symmetric. Observed results suggest asymmetry; re-orient the wick signal to favor overnight gap reversals, which are more persistent than intraday wick pressure.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy to penalize illiquid names as a cross-sectional liquidity filter.** — Illiquidity often drives noise in residual return calculations; adding a dedicated microstructure cost penalty helps the beta-neutral book avoid names where trade execution is unreliable.
2. **Added an interaction between lagged IMOEX market returns and individual stock betas to capture lead-lag cross-sectional diffusion.** — Market-wide information often diffuses into individual stocks at different speeds depending on beta, providing a structural lead-lag signal that is distinct from simple momentum.
3. **Re-oriented wick analysis to specifically target overnight gap (open vs. close) persistence instead of intraday wick pressure.** — Overnight gaps contain distinct information regarding news absorption; by favoring gap reversals, the model captures persistent overnight price shifts, moving away from high-noise intraday intraday wick pressure.

