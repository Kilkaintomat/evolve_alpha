# Factor `7a570f2c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8858b30`; explore=`648612a7`; inspirations=`72be62d8`, `cb81f7a3`

## Why this mutation
I am replacing the noisy IMAX-based recency signal with a robust price-volume divergence mechanism, which directly addresses the high turnover (109.6) and low information horizon reported by the lineage. By combining a 60-day price-volume correlation with a longer-term volatility-scaled trend, the factor will capture exhaustion regimes more effectively while significantly reducing churn via extended smoothing.

## Insights used
- turnover_reduction
- signal_decay
- strategy_mutation

## Concrete changes from the parent
1. **Replaced noisy price-recency (IMAX) with a price-volume divergence indicator (CORR(ret, volume, 60)).** — Simple recency metrics like IMAX are highly sensitive to price noise. Correlating returns with volume provides a structural proxy for institutional exhaustion or continuation, which is more predictive and less prone to erratic sign flips.
2. **Applied DECAYLINEAR(60) smoothing to the final alpha factor.** — The previous implementation suffered from rapid information decay (horizon 40) and extreme turnover. De-weighting older information linearly over 60 bars stabilizes the signal ranking and lowers the turnover penalty, directly attacking the fitness-destroying 0.274 turnover regularizer.
3. **Extended volatility normalization window from 20 to 90 bars.** — A 20-bar scale is too responsive to local noise, causing the signal to blow up during brief spikes. A 90-bar window provides a stable basis for volatility-weighting, reducing the frequency of extreme rank shifts.

