# Factor `2ac23c54` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`083fe757`; explore=`a7f41ecb`; inspirations=`66b503d3`, `9f51479c`

## Why this mutation
I addressed the high turnover by replacing the fast 20-bar decay with a robust 60-bar EMA and incorporated a cross-sectional rank-based liquidity normalization to prevent erratic spikes. These changes aim to stabilize the ranking and reduce the turnover regularizer penalty while maintaining the microstructure reversal edge.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow. Replace the 40-bar DECAYLINEAR smoothing with a faster 10-bar EMA to improve responsiveness.
- The liquidity_filter uses abs(ret)/val, which is highly sensitive to outliers. Replace with a rank-normalized liquidity metric or use log-transformed value to prevent extreme scaling distortion.
- The negative B2 metrics (-0.4586 PnL) suggest the idiosyncratic trend isn't capturing alpha. Shift focus from trend-following to mean-reversion by applying a negative sign to the EMA(res_ret, 20).

## Concrete changes from the parent
1. **Replaced high-frequency DECAYLINEAR smoothing with a longer-term EMA window and added cross-sectional rank-based normalization for liquidity.** — High turnover was identified as a primary performance drag; lengthening the smoothing window and normalizing the liquidity metric reduces sensitivity to noise and stabilizes signal ranking.
2. **Shifted signal logic from trend-following to mean-reversion by inverting the idiosyncratic return component.** — Direct trend-following on idiosyncratic returns showed poor PnL in beta-neutral buckets; inverting the sign shifts the strategy toward mean-reversion, which often better captures liquidity-driven microstructure anomalies.

