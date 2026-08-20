# Factor `55da9f89` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdfeadf9`; explore=`96d8b66c`; inspirations=`b4064f4c`, `f2d19a4d`

## Why this mutation
This mutation targets the high martin_recency volatility by introducing a volatility-of-volatility penalty and sharpens the regime filter with a non-linear SIGNEDPOWER transformation. These changes balance the momentum and vwap-reversal components, addressing the high factor_autocorr_raw while improving the stability of returns.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines momentum and vwap divergence, but their interaction is static. Evidence: factor_autocorr_raw is 0.94. Introduce a dynamic interaction term to better capture regime-dependent reversals.
- [strategy_mutation][harmful][high]: The martin_recency is poor (-4.27). The factor profit exhibits high drawdown volatility. Integrate a volatility-of-volatility (vol-of-vol) penalty to dampen influence during unstable periods.
- [strategy_mutation][beneficial][medium]: The macro_vol filter (USDRUB) is a strong idea but linear. Introduce a non-linear thresholding function (e.g., SIGNEDPOWER) to sharpen the regime filter's response to extreme spikes.

## Concrete changes from the parent
1. **Introduced a volatility-of-volatility penalty multiplier to dampen signal intensity during regimes of rapidly increasing idiosyncratic risk.** — High drawdown volatility often stems from sudden spikes in local volatility; penalizing the signal when the volatility of volatility is high stabilizes the book and improves martin_recency as observed in the lineage.
2. **Replaced linear macro-volatility scaling with a non-linear SIGNEDPOWER transformation on the regime filter.** — Linear filters underreact to extreme macro shocks (like USDRUB jumps); non-linear sharpening helps the factor withdraw from the market during extreme regime transitions, preserving capital.
3. **Implemented dynamic interaction between momentum and VWAP divergence using a regime-dependent weighting.** — Static weights lock the factor into one style; by dynamically adjusting the reversal vs trend-following mix based on local volatility, the factor adapts to market phase changes, reducing turnover and improving RankIC.

