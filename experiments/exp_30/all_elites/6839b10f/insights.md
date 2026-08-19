# Factor `6839b10f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a372184d`; explore=`51d9f814`; inspirations=`24897946`, `ee04f8aa`

## Why this mutation
The liquidity-reversal mechanism currently suffers from high crowding and sensitivity to microstructure noise. By residualizing the liquidity signal against market returns and applying a non-linear threshold to the spread proxy, I aim to improve beta-independence and cross-sectional stability.

## Insights used
- strategy_mutation [harmful] [high] The signal has high style_max_corr (0.903) and high signal_turnover_ann (141.2). The liquidity reversal mechanism is too crowded; introduce macro-conditioning on USDRUB or Brent trends to differentiate the signal.
- strategy_mutation [beneficial] [high] The beta-neutral performance (b2_net_pnl -0.79) is poor, suggesting the liquidity-reversal mechanism is not beta-independent. Residualize the liquidity signal by subtracting its REGBETA with market returns.
- threshold_tuning [fragile] [medium] The combination (spread_proxy * abnormal_vol) is likely sensitive to extreme outliers. Apply LOG or WINZORIZE to the spread_proxy before multiplying to improve cross-sectional stability.

## Concrete changes from the parent
1. **Introduced beta-residualization using REGBETA for the liquidity signal components.** — Residualizing against market returns ensures the factor captures idiosyncratic liquidity friction rather than market-wide liquidity beta, improving the beta-neutral book performance.
2. **Applied LOG transformation to the spread proxy and macro-conditioning via USDRUB trend interaction.** — LOG bounds the impact of extreme spread outliers to improve cross-sectional stability; macro-conditioning helps differentiate the signal from crowded standard liquidity-reversal factors.

