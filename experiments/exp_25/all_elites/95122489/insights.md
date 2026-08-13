# Factor `95122489` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`983cedba`; explore=`dca1d967`; inspirations=`3f7be14a`, `050eff43`

## Why this mutation
The previous Parkinson volatility model was too slow and auto-correlated. By integrating a shorter 20-bar window for intraday volatility and adding an overnight gap return component, I improve signal responsiveness (reducing autocorrelation) and create a multi-factor interaction that captures distinct microstructure alpha.

## Insights used
- The 20-60 day correlation between VWAP and lagged close is too slow, contributing to low RankIC (0.0059). Replace with a shorter, more responsive window like 20-60 days to capture faster microstructure dynamics.
- Integrate a microstructure factor like daily Parkinson range (High/Low) to proxy intraday volatility, which often provides better alpha signals than closing prices for beta-neutral books.

## Concrete changes from the parent
1. **Integrated a multi-scale volatility-to-liquidity mechanism by combining 20-bar Parkinson range with daily overnight gap returns.** — Combining intraday volatility (Parkinson) with overnight gap behavior creates a dynamic alpha signal that responds to both liquidity shocks and overnight information diffusion, moving away from overly persistent and slow-moving single-data factors.
2. **Reduced the smoothing window for volatility metrics from 60 to 20 bars.** — Expanding the search space by testing shorter windows allows the factor to catch faster market regime changes, directly addressing the low RankIC/decay horizon issues observed in previous iterations.

