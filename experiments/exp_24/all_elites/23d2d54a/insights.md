# Factor `23d2d54a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbf06af4`; explore=`5b11679a`; inspirations=`013bee44`, `57900457`

## Why this mutation
Used Parent 2's structure as a foundation because it is significantly lower in style correlation, and incorporated feedback to better manage tail risk and reduce turnover. Added an Amihud liquidity filter to improve structural trend consistency and introduced a neutral zone in the regime mask to stabilize trading behavior, addressing high drawdown and excessive churn.

## Insights used
- The current martin_recency is poor (-3.222). The factor uses a long-lookback (60) for Parkinson volatility. Replace the static 60-bar EMA with a shorter, more reactive window to capture localized tail-risk spikes.
- Regime mask (tanh(mkt_trend * 2.0)) is potentially too aggressive. The t-stats (3.95) are healthy, but the drawdown (0.54) is high. Add a neutral zone to the mask to avoid over-trading in noisy sideways markets.
- Current trend_consistency relies on RSQUARE_T/Parkinson. Introduce an Amihud liquidity ratio to filter out names where price movement is purely driven by low-volume liquidity gaps rather than structural trends.

## Concrete changes from the parent
1. **Implemented a neutral-zone regime filter and a reactive Parkinson-volatility dampener.** — By applying a tanh mask with a threshold and a faster EMA (20-bar) for Parkinson volatility, we reduce over-trading in flat markets and react more quickly to tail-risk spikes, which should improve the Martin ratio.
2. **Added an Amihud-based liquidity filter to the trend consistency component.** — Integrating Amihud liquidity helps distinguish between structural trends supported by volume and low-liquidity gaps, increasing the signal's information content and reducing the likelihood of trading illiquid noise.

