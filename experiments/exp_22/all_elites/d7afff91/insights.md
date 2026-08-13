# Factor `d7afff91` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17461277`; explore=`2e7d0e0a`; inspirations=`62f79f00`, `0ce3c517`

## Why this mutation
This program combines the structural linearity of the R-squared trend mechanism with a volume-weighted liquidity adjustment and volatility-normalization layer. By scaling the price-linearity signal with abnormal volume and dividing by trailing volatility, we improve the signal's robustness and risk-adjusted performance, addressing the high-volatility price trends observed in the parent.

## Insights used
- The current R-squared mechanism has high turnover (50 ann) and a slow autocorrelation (0.96). Introduce volume-based conditioning (e.g., turnover-weighting) to stabilize the ranking and reduce realized turnover costs.
- Factor autocorrelation (0.964) is excessive, leading to high signal stability but potentially trapping the book in stale, underperforming names. Incorporate a short-term reversal decay component to refresh signals.
- The low Martin ratio (-4.57) indicates poor risk-adjusted returns in recent blocks. Introduce a volatility-normalization layer (e.g., divide by trailing 20-day standard deviation) to penalize high-volatility price trends.

## Concrete changes from the parent
1. **Integrated volume-based conditioning to the trend linearity signal; specifically scaled the RSQUARE_T(close) by a liquidity-divergence factor (turnover ratio).** — This identifies trends fueled by high liquidity versus idiosyncratic noise, which is expected to lower the turnover regularizer by favoring more stable, volume-confirmed price movements.
2. **Added a volatility-normalization layer; divided the output by a 20-day trailing standard deviation.** — Normalizing by volatility penalizes price trends occurring in high-volatility regimes, directly addressing the poor Martin ratio and improving risk-adjusted returns.
3. **Introduced a short-term reversal component as a decay factor for the primary signal.** — Incorporating a short-term reversal component (1-day or 5-day return inverse) helps refresh signal stale state and prevents the book from being trapped in trend-following positions after an exhaustion point.

