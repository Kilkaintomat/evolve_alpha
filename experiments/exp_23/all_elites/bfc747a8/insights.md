# Factor `bfc747a8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb524b06`; explore=`0150167a`; inspirations=`cf3d1828`, `90d0f314`

## Why this mutation
I have replaced the high-turnover binary boolean signal with a robust, beta-neutralized price-volume interaction factor. By incorporating Parkinson range volatility and residual momentum, the mechanism captures structural alpha rather than short-term price noise, while smoothing ensures stability and lower turnover costs.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The negative b2_net_pnl and b2_sharpe demonstrate the factor fails to capture non-market risk. Incorporate a residualization step using REGBETA(ret, mkt_ret, 252) to ensure the factor is truly beta-neutral.
- The price pressure metric (c-l)/(h-l) is vulnerable to micro-volatility. Introduce a Parkinson range volatility denominator (high/low) to better normalize the intra-day price range.

## Concrete changes from the parent
1. **Implemented beta-neutralization via REGBETA and incorporated Parkinson range volatility as a scaling denominator.** — Beta-neutralization removes market sensitivity, improving the signal's focus on idiosyncratic alpha, while Parkinson range normalization stabilizes the price-pressure metric against intra-day micro-volatility.
2. **Increased signal decay horizon to 150 days and switched to a continuous ranking mechanism.** — Lengthening the decay horizon reduces signal churn and turnover costs, while continuous ranking avoids the volatility associated with binary thresholding.

