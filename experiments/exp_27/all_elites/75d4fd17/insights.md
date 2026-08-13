# Factor `75d4fd17` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6b2eae18`; explore=`af63e693`; inspirations=`372753ca`, `b56eb511`

## Why this mutation
The current factor suffers from high turnover and style-correlation by relying on noisy intraday momentum and excessive tail-scaling. This mutation shifts the mechanism towards a more stable, liquidity-aware structure by replacing noisy intraday pressure with a cross-sectional Amihud illiquidity proxy and embedding a calendar-aware macro tilt to decorrelate from standard momentum.

## Insights used
- turnover_optimization
- mechanism_diversification
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-turnover intraday pressure with a cross-sectional Amihud-based liquidity residual. Specifically, calculated daily Amihud as |ret|/value and subtracted the cross-sectional mean.** — Amihud liquidity is a robust, low-noise microstructure metric that better captures institutional participation than volume-price correlations, reducing signal noise and churn.
2. **Introduced a macro-conditioning mechanism using USDRUB sensitivity. Specifically, created a 60-day correlation between returns and USDRUB changes, and combined it with the core signal.** — Decorrelating from domestic momentum by anchoring the signal to exogenous macro regimes (FX) reduces style_max_corr and diversifies the alpha mechanism.
3. **Increased the smoothing frequency in DECAYLINEAR from 20 to 60 bars.** — Higher smoothing windows lower the signal turnover and rank autocorrelation, which directly alleviates the turnover penalty identified in the insights.

