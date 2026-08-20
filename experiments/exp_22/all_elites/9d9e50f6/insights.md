# Factor `9d9e50f6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2121848d`; explore=`569a3920`; inspirations=`ba7499e5`, `1180933c`

## Why this mutation
The parent program suffers from excessive turnover and rigid macro-regime signals, leading to poor signal persistence. I have introduced a smoother, range-based macro-regime dampener and replaced identity-like SIGNEDPOWER activations with a non-linear exponent to better filter noise, while simultaneously increasing EMA smoothing to improve signal stability.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (75.3) is significantly penalizing fitness (0.188 reg). The factor_autocorr_raw=0.9 is near the stability threshold; increase EMA smoothing windows to reduce churn.
- [policy_bias][rigid][medium]: Macro_regime (tanh(10*usd_delta)) creates extreme binary states. Replace or dampen the tanh multiplier to allow smoother transitions and capture non-linear macro sensitivity more effectively.
- [strategy_mutation][neutral][low]: Factor uses SIGNEDPOWER(..., 1.0), which currently acts as an identity function. Introduce a non-linear exponent (e.g., 1.5 or 2.0) to penalize weak signals and amplify high-conviction opportunities.

## Concrete changes from the parent
1. **Introduced a dampened sigmoid macro-regime filter; specifically changed tanh(10 * usd_delta) to tanh(5 * usd_delta) and applied a non-linear exponent of 1.5 to the overall composite signal.** — Reducing the tanh sensitivity allows the model to differentiate between moderate and extreme macro states rather than forcing a binary classification. Increasing the exponent to 1.5 helps prioritize high-conviction signals while penalizing weak ones, reducing noise in the final ranking.
2. **Increased the EMA smoothing window from 15 to 40 for the final ranking.** — Higher smoothing windows reduce short-term churn and signal noise, directly addressing the high turnover regularizer penalty and improving the stability of the long-only book path.

