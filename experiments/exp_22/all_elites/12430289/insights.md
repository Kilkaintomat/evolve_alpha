# Factor `12430289` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b835550b`; explore=`a4be2591`; inspirations=`d943fb69`, `8d378185`

## Why this mutation
I have combined the liquidity-sensitive microstructure framework of the high-fitness parent with a new regime-dependent cross-sectional mechanism, replacing brittle correlation interactions with a volatility-weighted residual momentum approach. By incorporating USDRUB trends and Parkinson-range volatility conditioning, the signal gains structural robustness and persistence, addressing the high turnover and low ICIR issues observed in the lineage.

## Insights used
- The factor has excessive persistence (factor_autocorr_raw=0.997). The 40-bar EMA decay over-smooths the signal, resulting in high style correlation (0.794) with momentum. Reduce EMA window to 10-20 bars to increase responsiveness.
- The beta-neutral book (b2_net_pnl = -0.0766) performs poorly, while total book PnL is positive. The ranking is capturing market-beta correlation rather than idiosyncratic skill. Subtract trailing REGBETA * mkt_ret from the final signal.
- Incorporate macro-conditioning by multiplying the signal by the sign of the 60-day moving average of USDRUB or BRENT returns, allowing the mechanism to flip sign during regime shifts.
- Incorporate Parkinson range volatility (high/low) as a divisor in the final ranking to penalize high-volatility stocks, which currently contribute to the poor Martin ratio (-2.351).

## Concrete changes from the parent
1. **Implemented a regime-aware residualization mechanism by subtracting the trailing beta-weighted market return and then scaling the signal by the sign of the 60-day USDRUB moving average trend.** — This addresses the failure of the market-neutral book by forcing the signal to capture idiosyncratic alpha while adapting to changes in the FX-driven macro environment, which is critical for MOEX.
2. **Replaced the brittle 40-bar EMA decay with a 15-bar EMA for higher signal responsiveness and used Parkinson range volatility as a cross-sectional divisor.** — Reducing decay length increases signal frequency to combat excessive persistence, while Parkinson volatility normalization provides a more robust, range-based measure of risk than standard deviation.

