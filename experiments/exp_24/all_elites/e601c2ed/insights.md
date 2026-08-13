# Factor `e601c2ed` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0195e4f0`; explore=`b08b95a3`; inspirations=`d662eb15`, `b4a85371`

## Why this mutation
The signal autocorrelation of 0.994 indicates a highly rigid, slow-moving factor that misses short-term alpha opportunities; I am introducing a more responsive regime filter and reducing the decay horizon to improve signal vitality. By scaling the gap component relative to its recent average, I also reduce noise in the intraday signal to improve rank stability and overall fitness.

## Insights used
- The signal autocorrelation of 0.994 is excessively high, leading to high signal turnover (15.2 vs target <10). Mutation should introduce more responsiveness by lowering the 180-day DECAYLINEAR window.
- The regime_mask using tanh(4.0 * (EMA60-EMA252)) effectively reduces market-exposure risk, contributing to positive b2_net_pnl. Increase the gain multiplier to 6.0 to sharpen the regime-switching behavior.
- The gap component (o/prev_c) is a strong intraday indicator. Scaling this relative to the 20-day average gap magnitude may reduce noise and improve the rank correlation.

## Concrete changes from the parent
1. **Increased regime-switching responsiveness by sharpening the tanh activation function multiplier from 4.0 to 6.0.** — Higher gain multipliers create a more decisive threshold for entering/exiting market regimes, which helps the strategy avoid exposure during trend reversals, a key requirement for persistent fitness.
2. **Reduced signal inertia by decreasing the long-term decay window from 180 to 120 days.** — High signal autocorrelation is a drag on fitness; reducing the decay window allows the signal to incorporate new information faster, decreasing autocorrelation and improving adaptation.
3. **Implemented relative scaling for the overnight gap component by normalizing against a 20-day trailing mean absolute gap.** — Normalizing raw gap returns by their recent volatility suppresses noise, allowing the cross-sectional ranking to favor stocks with statistically significant gap moves rather than random intraday noise.

