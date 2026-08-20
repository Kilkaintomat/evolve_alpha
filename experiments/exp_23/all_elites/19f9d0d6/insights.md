# Factor `19f9d0d6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`692152ee`; explore=`291a864e`; inspirations=`fd5a3d45`, `cb9caf0a`

## Why this mutation
I am introducing a macro-regime interaction by scaling the signal with the 252-day trend of USDRUB to address the style-cluster issue and poor Martin ratio. I am also reducing the beta-residualization window to 60 days to better capture time-varying factor sensitivities and reduce the lag in idiosyncratic signal extraction.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on a static 60-day DECAYLINEAR, causing high rank autocorrelation (0.972). Mutation should introduce dynamic decay or volatility-scaled windows to reduce turnover and align with market regimes.
- [policy_bias_optimization][fragile][medium]: The beta-neutral book B2 fails significantly (b2_sharpe -1.05). The current residualization using REGBETA(signal, mkt_ret, 252) might be overly aggressive; consider shortening the residualization window to 60-120 days to track market-beta decay.
- [new_mechanism][beneficial][medium]: Integrate a macro-regime interaction, such as scaling the signal by the 252-day trend of USDRUB or BRENT, to shift the factor's stance based on exogenous market environment.

## Concrete changes from the parent
1. **Introduced a macro-regime scaling factor by multiplying the primary alpha with the 252-day normalized trend of the USDRUB exchange rate.** — This change allows the factor to adapt its risk stance or directionality based on the currency regime, helping to diversify the mechanism away from pure momentum clones and improving the cross-regime consistency measured by the Martin ratio.
2. **Shortened the beta-residualization window from 250 bars to 60 bars.** — A 250-bar window is too slow to capture time-varying market sensitivities in the MOEX environment. Moving to 60 bars allows a more responsive removal of market-beta, which improves the extraction of truly idiosyncratic stock-specific signals.

