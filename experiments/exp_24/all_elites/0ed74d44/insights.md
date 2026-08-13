# Factor `0ed74d44` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fef4f9b8`; explore=`376be22a`; inspirations=`d6a9c5f3`, `86ac84e8`

## Why this mutation
The signal turnover was successfully reduced, but the aggressive smoothing (140 days) trapped the signal in a cycle of high autocorrelation. I have incorporated a hybrid strategy that uses a faster, volume-based liquidity signal (abnormal turnover) to add responsiveness and a more balanced regime filter to reduce the reliance on extreme market regime shifts.

## Insights used
- [signal_smoothing][rigid][high]
- [mechanism_expansion][beneficial][high]
- [regime_filtering][beneficial][medium]

## Concrete changes from the parent
1. **Reduced smoothing window and added abnormal turnover.** — Decreased DECAYLINEAR smoothing window from 140 to 75 to improve signal responsiveness and lower autocorrelation. Added abnormal turnover (turnover / TS_MEAN(turnover, 20)) to capture institutional liquidity shocks, which provides an alpha source independent of price-only momentum.
2. **Relaxed the market regime filter.** — Modified the tanh-based regime filter scaling factor from 15 to 5 to allow for more nuanced signal exposure and reduce the volatility of the signal magnitude during trend-less periods.

