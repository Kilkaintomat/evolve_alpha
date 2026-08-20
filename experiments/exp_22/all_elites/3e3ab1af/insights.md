# Factor `3e3ab1af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`900f0de6`; explore=`a39b3294`; inspirations=`eaff599d`, `abbe9ffa`

## Why this mutation
The previous mechanism suffered from high turnover and style correlation due to reliance on raw 20-day returns and static liquidity metrics. I have replaced the momentum component with a beta-residualized trend signal and introduced non-linear scaling for liquidity to capture regime-dependent mean reversion, balancing responsiveness with factor stability.

## Insights used
- [strategy_mutation] (beneficial) (medium): The momentum component uses a raw 20-day return. The cross-section is correlated with styles (style_max_corr=0.762). Incorporate a beta-residual version using REGBETA to reduce market style dependency.
- [strategy_mutation] (beneficial) (medium): Amihud liquidity (micro_signal) is a strong candidate for expansion. Replace constant 1e-6 with a rolling median value to better normalize turnover shocks across different liquidity regimes.

## Concrete changes from the parent
1. **Beta-residualized momentum construction; replaced raw 20-day return with the residual of a 20-day rolling REGBETA against market returns.** — Residualizing against the market return isolates idiosyncratic price momentum, reducing style correlation with the broader market index and improving the independence of the alpha factor.
2. **Dynamic liquidity normalization for Amihud illiquidity; replaced the static denominator (1e-6) with a rolling 60-day median value.** — Using a rolling median denominator makes the illiquidity signal adaptive to cross-sectional shifts in market liquidity, preventing static thresholds from causing noise in different volatility regimes.

