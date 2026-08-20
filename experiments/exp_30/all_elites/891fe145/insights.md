# Factor `891fe145` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5f9c05c9`; explore=`24897946`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
The current mechanism suffers from excessive turnover and noise in the Parkinson volatility scaling. I am replacing the volatile H/L Parkinson proxy with a more robust, liquidity-conditioned reversal signal (using Abnormal Volume) and adjusting the decay to 90 bars to prioritize persistence and reduce turnover regularizer impact.

## Insights used
- The overnight gap signal is negatively correlated with future returns, evidenced by a negative rank_ic (-0.0046). The current strategy bets on gap continuation; mutation should flip the sign (multiply by -1) to exploit reversal.
- Signal turnover is excessive (339.4), leading to a high regularizer (0.848) that drags fitness. Replace the 60-bar EMA with a stronger decay or volatility-weighted smoothing to stabilize the signal ranking.
- Interaction between gap and turnover is too noisy. Integrate 'vwap' or 'low/high' range (Parkinson vol) to measure intraday liquidity risk instead of relying solely on shares-based turnover, which is inconsistent across tickers.

## Concrete changes from the parent
1. **Inverted the sign of the overnight gap signal to exploit reversal rather than continuation.** — Historical evidence (negative rank_ic) indicated that the gap signal was working against price reversal; flipping the sign directly targets the reversion anomaly.
2. **Replaced short-term EMA smoothing with a 90-bar DECAYLINEAR filter and conditioned the gap signal with abnormal volume.** — Extending the signal horizon reduces turnover churn, while conditioning on volume ensures the signal reflects institutional conviction rather than retail noise, improving robustness.

