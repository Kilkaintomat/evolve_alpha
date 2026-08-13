# Factor `f4858cd6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`5da6211e`; inspirations=`5b023ca6`, `856b7297`

## Why this mutation
The existing strategy suffered from excessive churn and weak momentum alignment. I introduced a liquidity-weighted residual return mechanism and increased EMA smoothing to significantly reduce signal turnover (addressing the 45.0 turnover issue), while adding Brent-beta exposure to replace the ineffective USDRUB macro trend.

## Insights used
- The momentum signal is weak (RankIC 0.0044). The volume-weighted return calculation `ret * volume` is noisy. Replace with a liquidity-adjusted return via Amihud or direct turnover ratio normalization.
- Signal turnover is excessive at 45.0 (target <20). The EMA span 10 and 20-day mean are too reactive. Increase smoothing spans to 40-60 bars to reduce turnover and churn.
- The USDRUB macro trend is poorly aligned (RankICIR -0.054). Replace global macro indicators with cross-sectional macro-beta exposure, specifically sensitivity to Brent or RUONIA innovations.

## Concrete changes from the parent
1. **Implemented residualized, liquidity-adjusted momentum.** — Replacing noisy volume-weighted returns with a beta-neutral residual return (regressing against market) improves alpha quality. Dividing by a rolling median turnover ratio acts as a liquidity-adaptive throttle, suppressing noisy signals in illiquid names.
2. **Introduced Brent-beta regime conditioning.** — Replacing the poorly performing USDRUB trend with a 60-day rolling correlation to Brent innovations captures cross-sectional sensitivity to oil-price shocks, which is a structural driver of the MOEX market, improving rank-sign consistency.
3. **Increased signal smoothing and turnover regularization.** — Extending the internal EMA span from 10/20 to 60 bars directly targets the high turnover (45.0) observed in the parent, forcing the ranking to capture more durable, slower-moving trends that survive execution costs and T+1 fill lags.

