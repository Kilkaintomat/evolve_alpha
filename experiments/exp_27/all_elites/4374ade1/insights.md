# Factor `4374ade1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`da8195dc`; inspirations=`a85a3af2`, `c2c04350`

## Why this mutation
This mutation preserves the structural reversal mechanism while replacing the high-turnover, noisy 230-bar correlation with a more robust volume-price interaction metric (VWAP-close ratio) and a liquidity-conditioned trend. These changes aim to improve the IC by aligning with microstructure frictions while reducing turnover.

## Insights used
- [mechanism_design][harmful][high]: Current signal turnover (48.2) is high, incurring a 0.12 penalty. Reduce reliance on noise-heavy TS_CORR(230) and prioritize shorter, more robust windows or non-linear volume-price relations.
- [new_mechanism][beneficial][high]: Introduce an overnight-gap component (open/close) or volume-weighted price deviation (vwap/close ratio). High turnover suggests price-volume interaction is more predictive than raw long-term correlations.
- [policy_bias][beneficial][medium]: The factor has a low IC (0.0059) and t-stat (1.70). The mechanism fails to capture residual return consistently. Bias the next mutation toward Amihud liquidity or Corwin-Schultz spread to exploit microstructure frictions.

## Concrete changes from the parent
1. **Replaced the high-turnover long-term correlation term with a VWAP-to-Close deviation metric.** — Long-window correlations (230 bars) introduce excessive noise and turnover without meaningful signal persistence. A VWAP-to-Close ratio captures intraday microstructure flow and VWAP pressure, which is more directly predictive of short-term residual returns.
2. **Introduced an Amihud-based liquidity factor to regularize the signal.** — Amihud liquidity (daily absolute return / volume) provides a structural filter to ensure the factor respects microstructure frictions, helping the beta-neutral book perform more consistently in a market where liquid stocks behave differently from illiquid ones.

