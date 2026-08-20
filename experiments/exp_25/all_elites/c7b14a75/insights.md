# Factor `c7b14a75` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65137898`; explore=`a1c419b2`; inspirations=`a701c9bd`, `eac8043b`

## Why this mutation
I am introducing a cross-sectional product interaction between the microstructure-based alpha and a dividend-yield normalization to escape the high correlation with existing momentum and liquidity styles. By incorporating div_yield as a structural anchor, I dampen the volatility of the microstructure signals while reducing style crowding, aiming to lower the style_max_corr below 0.9.

## Insights used
- [style_diversification][harmful][high]
- [data_usage][beneficial][low]
- [alpha_construction][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated dividend yield as a scaling factor for the alpha signal; specifically, multiplied the microstructure-based alpha by (1 + div_yield) raised to a power.** — Dividend yield provides a structural, non-momentum anchor that helps distinguish the alpha from pure momentum/liquidity clones. This encourages the model to favor names with dividend support, which typically exhibit lower idiosyncratic volatility and lower turnover.
2. **Replaced additive cross-sectional construction with multiplicative interactions.** — Additive combination of raw signals often increases style crowding and makes the factor sensitive to outlier magnitudes across different components. Multiplicative conditioning ensures that signals are only significant when they agree in sign/magnitude, reducing noise and improving signal uniqueness.

