# Factor `164def90` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`23ee227e`; explore=`0527afec`; inspirations=`1b347e06`, `e44ff79b`

## Why this mutation
I am transforming the high-churn, short-term reversal signal into a robust, beta-neutral, macro-conditioned factor. By replacing the 1-day delta logic with a beta-residualized return interacted with a Brent-oil trend, I address the harmful lack of predictive power while smoothing the signal to reduce turnover costs.

## Insights used
- The current factor is a high-churn, short-term reversal signal with an ic_decay_horizon of 1.0. High signal turnover (273.1) leads to excessive costs; replace with a lower-frequency mechanism.
- Implement a smoothing mechanism like EMA or DECAYLINEAR on the final ranking to increase factor_autocorr_raw above 0.9.
- To improve rank_ic, switch to beta-residualized returns by subtracting (REGBETA(ret, mkt_ret, 252) * mkt_ret.shift(1)) from the return components.

## Concrete changes from the parent
1. **Replaced short-term price delta logic with beta-residualized returns adjusted for macro-regime trends.** — Moving from high-frequency microstructure noise to beta-neutralized structural returns improves predictive power and reduces reliance on unstable daily reversal anomalies.
2. **Integrated DECAYLINEAR smoothing on the composite signal to reduce rank turnover.** — High churn was penalized by the turnover regularizer; a 126-bar smoothing window ensures the factor remains persistent and aligns with the target decay horizon, boosting fitness.

