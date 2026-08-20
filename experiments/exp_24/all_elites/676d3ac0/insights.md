# Factor `676d3ac0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`04cdf2cd`; explore=`be7118c7`; inspirations=`cad0125d`, `cecffd26`

## Why this mutation
The previous mechanism suffered from extreme turnover and poor risk-adjusted performance due to over-reliance on a broad, slow signal blend and ineffective volatility suppression. This version introduces a leaner, momentum-residual hybrid that uses a significantly faster decay for signal responsiveness and a more robust, non-linear volatility normalization, addressing the high-turnover penalty and improving tail-risk management.

## Insights used
- High turnover (130.4) significantly penalizes fitness. Current DECAYLINEAR(360) is too slow to react; increase decay to reduce signal noise and lower annual turnover.
- B2 net PnL is negative (-0.32). The factor is not market-neutral. Subtract the trailing 60-bar beta to the market to improve cross-sectional residual prediction.
- Dampener using 60-bar Parkinson volatility is highly correlated with signal components. Replace with Amihud liquidity measure or volume-price correlation to capture different information.

## Concrete changes from the parent
1. **Implemented market-neutral residual returns using 60-bar rolling beta regression.** — Subtracting market exposure (ret - beta * mkt_ret) isolates idiosyncratic alpha, which is critical for positive B2 PnL and long-term stability.
2. **Replaced Parkinson-volatility dampener with an Amihud-based liquidity filter.** — Parkinson volatility was highly correlated with price signals, leading to redundant risk weighting; Amihud provides an independent proxy for liquidity risk.
3. **Shortened decay windows for DECAYLINEAR from 360 to 90 bars and introduced exponential smoothing for liquidity measures.** — Faster decay improves responsiveness to recent market regimes, reducing signal lag and lowering turnover by tracking information decay more precisely.

