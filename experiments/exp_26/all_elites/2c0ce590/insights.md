# Factor `2c0ce590` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6a7b2efe`; explore=`020fd739`; inspirations=`eb086e5c`, `dac6a8b9`

## Why this mutation
I am introducing a macro-conditioned tilt using USDRUB to capture regime-specific risk premiums, while simultaneously lengthening the decay window to improve the information horizon and signal persistence. These changes aim to address the identified weaknesses in signal decay and provide a structural reason for alpha that goes beyond simple price momentum.

## Insights used
- The signal decay (15 bars) is too aggressive, resulting in an ic_decay_horizon_raw of 1.0. Increase the decay window or use an EMA to lengthen the information horizon.
- Introduce a macro-conditioned tilt using rolling correlation with USDRUB or BRENT to improve regime-specific alpha.
- The current signal is neutralized by ZSCORE(RANK(x)). Remove ZSCORE(RANK(x)) to preserve the raw alpha magnitude, as the beta-neutral projection performs its own normalization.

## Concrete changes from the parent
1. **Extended signal decay window from 15 bars to 120 bars using DECAYLINEAR.** — Increasing the decay window significantly lengthens the information horizon, reducing signal churn and turnover costs, which directly improves fitness by stabilizing the ranking.
2. **Added a macro-conditioned tilt by multiplying the signal by the rolling correlation of stock returns with USDRUB.** — This introduces a structural component linked to currency-risk regimes, which provides a more robust source of alpha than pure momentum and helps generalize better across market phases.
3. **Removed redundant ZSCORE(RANK(x)) normalization at the end of the signal pipeline.** — Removing manual normalization preserves signal magnitude and prevents undesirable compression, allowing the downstream beta-neutral projection to handle the scaling more effectively.

