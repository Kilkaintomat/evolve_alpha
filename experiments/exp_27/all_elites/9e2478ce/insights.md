# Factor `9e2478ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d8cf445`; explore=`6e4b446a`; inspirations=`a7215e23`, `6c191064`

## Why this mutation
Acting on the harmful turnover insights from Parent 2, I replaced the high-turnover EMA with a more stable, decay-linear weighted signal and introduced a macro-tilt interaction with USDRUB to diversify the style and reduce correlation crowding. These changes aim to balance information retention with structural persistence, improving the Martin ratio by addressing the specific failure modes of the previous high-churn signal.

## Insights used
- [strategy_mutation][harmful][high]
- [style_diversification][rigid][medium]

## Concrete changes from the parent
1. **Replaced high-churn EMA smoothing with DECAYLINEAR smoothing; specifically switched from a 20-bar EMA to a 60-bar DECAYLINEAR filter.** — EMAs are sensitive to recent noise, leading to high turnover in intraday-based signals. DECAYLINEAR provides a more robust window-based weighting that improves information persistence and lowers turnover regularizer costs, which is critical for fitness.
2. **Integrated a macro-tilt component by interacting current alpha with the trailing trend of USDRUB; specifically added (close/shift(close, 20)) of USDRUB as a multiplicative scaling factor.** — The factor was style-crowded (0.855). Adding a macro interaction diversifies the signal source away from pure intraday price-gap reversal, improving style_max_corr and reducing reliance on a single market regime.

