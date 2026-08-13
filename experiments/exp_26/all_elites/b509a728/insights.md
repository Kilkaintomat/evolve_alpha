# Factor `b509a728` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`9879e883`; inspirations=`2b706ae9`, `4a5feb5b`

## Why this mutation
Increased the smoothing window using DECAYLINEAR to lower the signal turnover and improve adherence to the 10x range, while adding a liquidity-conditioned microstructure friction component to stabilize the beta-neutral book construction.

## Insights used
- High turnover (147.3 annual) limits fitness. The factor is too sensitive to transient microstructure noise. Increase decay in gap_signal and pressure components to lower turnover and improve consistency.
- Replace the simple EMA(60) in gap_signal with a DECAYLINEAR to give more weight to recent information, potentially capturing momentum shifts better while maintaining a similar turnover profile.

## Concrete changes from the parent
1. **Replaced simple EMA smoothing with DECAYLINEAR (window=120) to reduce signal churn.** — High churn directly penalizes the fitness function via the turnover regularizer. DECAYLINEAR provides a more responsive yet smoother signal surface than EMA, reducing noise-driven trades while preserving recent predictive information.
2. **Dynamic scaling of microstructure components by liquidity-weighted proxies.** — Integrating liquidity conditioning via turnover and Amihud-proxies helps avoid high-turnover junk stocks that inflate short-leg borrow costs, improving the beta-neutral book's net performance.

