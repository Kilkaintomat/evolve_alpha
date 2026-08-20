# Factor `6e66773e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99f1e5af`; explore=`091440ba`; inspirations=`4f08f7e3`, `981b9f10`

## Why this mutation
The prior structure suffered from excessive signal turnover and volatility, hindering net PnL. I introduced a volume-weighted return drift component to better capture microstructure exhaustion and applied an EMA-smoothed Parkinson volatility scaler to stabilize the ranking, directly addressing identified fragile patterns while maintaining the beneficial beta-neutralization mechanism.

## Insights used
- The signal uses a 60-day EMA smoothing, which results in a high factor_autocorr_raw (0.968). While stable, this likely causes excessive lag and hurts the martin_recency (-4.31).
- Replace the simple 20-day reversal with a volume-weighted reversal to capture microstructure friction more effectively as per the diversity guidelines.
- Parkinson volatility scaling (final_signal / vol) is volatile itself. Apply EMA smoothing to the volatility component to reduce factor churn and stabilize the ranking across market regimes.

## Concrete changes from the parent
1. **Replaced simple 20-day reversal with a volume-weighted return drift component and introduced EMA smoothing for the Parkinson volatility denominator.** — High turnover and rank noise often stem from unscaled or overly sensitive microstructure signals. Volume-weighting the return drift captures execution conviction better, while smoothing the volatility scaler prevents artificial signal spikes, reducing turnover and enhancing stability.

