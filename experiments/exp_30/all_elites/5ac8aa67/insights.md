# Factor `5ac8aa67` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51d9f814`; explore=`a372184d`; inspirations=`24897946`, `46a6932f`

## Why this mutation
The liquidity-reversal signal is refined by residualizing it against market returns to improve beta-independence and by applying LOG-based bounds to normalize the spread and volume components, which mitigates sensitivity to noise and outliers. This approach directly addresses the identified harmful style crowding and high turnover while preserving the beneficial liquidity-taking mechanism.

## Insights used
- The beta-neutral performance (b2_net_pnl -0.79) is poor, suggesting the liquidity-reversal mechanism is not beta-independent. Residualize the liquidity signal by subtracting its REGBETA with market returns.
- The combination (spread_proxy * abnormal_vol) is likely sensitive to extreme outliers. Apply LOG or WINZORIZE to the spread_proxy before multiplying to improve cross-sectional stability.
- Signal turnover is 557.1, causing a massive turnover_reg of 1.393. The current 20-bar DECAYLINEAR smoothing is insufficient. Increase the smoothing window or apply TS_MEAN to the raw signal to reduce daily churn.

## Concrete changes from the parent
1. **Beta-residualized the raw liquidity signal using REGBETA with IMOEX returns.** — Residualizing the signal removes market-beta exposure, which directly improves the beta-neutral book performance (b2_net_pnl) and helps the factor focus on stock-specific liquidity anomalies.
2. **Applied LOG transformation to the spread proxy and abnormal volume components before multiplication.** — LOG transformation bounds the influence of extreme spikes in spread and turnover, making the cross-sectional ranking more robust and less prone to noise-driven outliers.
3. **Increased the smoothing window for the final signal from 20 to 150 bars using DECAYLINEAR.** — A significantly longer decay window reduces high-frequency noise and stabilizes the ranking, which is essential for lowering signal turnover and managing the turnover_reg penalty.

