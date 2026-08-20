# Factor `0df13fa1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6bc9d324`; explore=`8a443589`; inspirations=`7f3a48da`, `6914f749`

## Why this mutation
The signal was suffering from over-complexity in multiplicative interactions and high turnover. I have introduced an additive, rank-based combination of uncorrelated institutional flow and mean reversion signals, while simplifying the liquidity gating to a more robust approach to improve signal consistency.

## Insights used
- High factor_autocorr_raw (0.978) and signal_turnover_ann (37.2) indicate excessive churn.
- The composite signal combines flow, gap, and micro-exhaustion with equal weights. The low rank_ic (0.0064) suggests the components may be noise-canceling
- The mean_reversion component uses a 5-day return rank. Given the 15.5 bar IC decay, the 5-day window is too short; shift toward a 10-20 day window

## Concrete changes from the parent
1. **Transition from multiplicative signal interaction to an additive, rank-normalized combiner.** — Multiplicative interactions can lead to signal cancellation and extreme sensitivity to outliers; additive rank combination improves robustness and sign consistency.
2. **Increased mean-reversion window from 5 to 20 days.** — Aligning the reversion window with the observed 15+ bar information decay horizon ensures the signal captures persistent patterns rather than transient noise.
3. **Simplified liquidity gating and smoothing.** — Reducing complexity in the liquidity gate and increasing smoothing consistency lowers the turnover regularizer, which is essential given the high historical signal_turnover_ann.

