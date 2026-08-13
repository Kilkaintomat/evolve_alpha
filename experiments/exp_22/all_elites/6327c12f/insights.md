# Factor `6327c12f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6657308a`; explore=`420f72f4`; inspirations=`cc7bf032`, `20a3793c`

## Why this mutation
This strategy synthesizes the high-information-content 'low/close' ratio with a smoothing decay mechanism to address excessive turnover found in Parent 2. By implementing a beta-residualized decay-weighted signal, it targets improved RankIC and consistent performance while stabilizing volatility.

## Insights used
- [strategy_mutation][beneficial][medium]: Incorporate volume-weighting. Use 'value' or 'volume' data to condition the 'low/close' ratio, focusing on liquidity-validated price movements to avoid trading at spurious price levels.
- [feature_engineering][beneficial][high]: The current factor fails to adjust for market-wide risk. Use REGBETA on the 'low/close' ratio against market returns to derive a beta-residualized version, improving the RankIC (currently 0.0188).
- [strategy_mutation][beneficial][high]: The current IMAX10 factor has high turnover (signal_turnover_ann=117.5) and low rank autocorrelation. Introduce a decay function (e.g., DECAYLINEAR) to smooth the signal and reduce turnover regularizer impact.

## Concrete changes from the parent
1. **Implemented a volume-weighted residual momentum oscillator using DECAYLINEAR to smooth the price-relative signal.** — Smoothing the signal with DECAYLINEAR addresses high turnover regularizers while volume-weighting ensures the signal reflects liquidity-validated price pressure rather than noise.
2. **Beta-residualized the signal using REGBETA against the market return to isolate idiosyncratic price movement.** — Residualization removes market-wide beta exposure, ensuring the factor captures security-specific anomalies which are more persistent and less prone to market-regime shocks.

