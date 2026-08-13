# Factor `fc1ad6c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43c3d133`; explore=`fe8da74b`; inspirations=`d32b8de0`, `49bf367d`

## Why this mutation
Increased the decay window to stabilize ranking and reduce signal churn, directly addressing the turnover regularizer penalty. Introduced a multi-factor interaction between residual returns, liquidity friction, and volatility to lower style correlation with canonical momentum.

## Insights used
- The current liquidity-risk premium (resid_ret / turnover) is highly sensitive to turnover spikes, increasing churn (signal_turnover_ann=65.5). Replace with a smoothed turnover ratio or use log(turnover) to dampen volatility.
- The factor_autocorr_raw of 0.890 is close to the threshold where excessive turnover costs hurt fitness. Increase the DECAYLINEAR window from 30 to 45-60 to stabilize the ranking and reduce churn.
- The gap anomaly (open/close.shift(1)) is currently additive. Given the high style_max_corr (0.773), try multiplicative interaction with volatility-adjusted returns to break momentum correlation and lower niche overlap.

## Concrete changes from the parent
1. **Increased decay window from 30 to 60 bars.** — This stabilizes the signal ranking and reduces daily turnover, mitigating the fitness penalty incurred by the regularizer.
2. **Replaced raw turnover division with log(turnover + 1).** — Log transformation reduces sensitivity to extreme turnover spikes, creating a more stable liquidity-risk premium.
3. **Applied multiplicative interaction between the gap anomaly and volatility-adjusted returns.** — Multiplicative signals often reduce style correlation compared to simple addition, helping to diversify the mechanism signature.

