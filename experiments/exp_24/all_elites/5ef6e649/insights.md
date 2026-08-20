# Factor `5ef6e649` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`8899a0df`; inspirations=`ee1e5806`, `f03ae666`

## Why this mutation
I am replacing the overly aggressive and slow 504-bar DECAYLINEAR with a more responsive 90-bar window to address high signal turnover and poor RankIC decay. Additionally, I am replacing the drawdown-based dampener with a volatility-weighted combination of factors to provide a more stable, risk-adjusted signal that better captures regime changes.

## Insights used
- The DECAYLINEAR(raw_signal, 504) smoothing creates excessive turnover (46.8). Reduce the window to 60-120 days to capture faster regime changes and improve RankIC decay, raising the RankICIR.
- Add a cross-sectional lead-lag mechanism using the correlation between the stock's return and the lagged IMOEX return (REGBETA(ret, mkt_ret.shift(1), 60)). This provides a new, non-canonical signal source.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 504 to 90 bars to improve signal responsiveness.** — Long decay windows were causing excessive signal sluggishness and high turnover without better predictive power; a 90-bar window balances noise reduction with necessary signal freshness.
2. **Integrated a cross-sectional lead-lag mechanism using REGBETA between current returns and lagged market returns.** — Incorporating market-lagged dynamics introduces a non-canonical alpha source that captures lead-lag inefficiencies in price discovery, improving signal diversity and performance.

