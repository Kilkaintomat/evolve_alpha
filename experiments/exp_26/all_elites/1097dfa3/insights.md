# Factor `1097dfa3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b706ae9`; explore=`5b5f76b2`; inspirations=`a1ae36e8`, `128be94a`

## Why this mutation
The existing 60d decay was smoothing out too much signal information, leading to high autocorrelation and poor recency performance. I reduced the smoothing window to 30d for better responsiveness and introduced an Amihud-style liquidity impact term to better adapt the signal coverage in volatile regimes.

## Insights used
- turnover_reduction
- mechanism_shift
- signal_blending

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 60 to 30 days to improve signal recency and responsiveness.** — High lag-1 autocorrelation (0.995) indicated that the factor was too slow to adapt to recent market regimes, hurting recency-weighted metrics. A shorter decay window allows the signal to capture intraday mean-reversion more effectively.
2. **Integrated an Amihud liquidity impact term as a signal component.** — Standard volatility normalization often misses the specific impact of volume-constrained liquidity shocks. Adding an Amihud-style term provides a more structural mechanism for alpha capture compared to pure price-VWAP divergence.
3. **Replaced simple risk_gate with a non-linear volatility weighting via SIGNEDPOWER.** — Uniform risk-gate dampening can over-penalize large but high-conviction moves. SIGNEDPOWER allows for more precise control over the factor's cross-sectional tails in high-volatility environments.

