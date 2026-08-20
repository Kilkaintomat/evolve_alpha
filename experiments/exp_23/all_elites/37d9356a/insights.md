# Factor `37d9356a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7dd1a8e7`; explore=`a769ec44`; inspirations=`f5630865`, `1a95d1e9`

## Why this mutation
The factor incorporates a new 'Liquidity Gap' mechanism to capture liquidity-driven reversals, addressing the need for non-momentum signals. It also introduces a volatility-cap mechanism to stabilize performance during regimes that previously caused drawdowns and poor Martin Recency scores.

## Insights used
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Integration of a Relative Liquidity Gap component: (value / rolling_median_value) - 1.0.** — This new mechanism captures liquidity-driven reversals, diversifying the signal from the momentum core and aiming to reduce style_max_corr by relying on turnover dynamics rather than price trends.
2. **Volatility-cap gating via conditional multiplier: 1.0 / (1.0 + exp(10 * (target_vol - threshold))).** — This acts as a dynamic risk management layer that reduces exposure to high-drawdown candidates during market stress, aiming to improve Martin Recency and stabilize tail-risk.

