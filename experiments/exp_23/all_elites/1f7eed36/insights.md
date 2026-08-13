# Factor `1f7eed36` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eed5ee21`; explore=`95b02dd8`; inspirations=`e76ae531`, `22030d66`

## Why this mutation
I am shifting the reversal mechanism from a simple price-channel ratio to a volume-normalized liquidity-flow metric, which addresses the high-turnover/low-persistence issue identified in the parent. By integrating an EMA-based turnover stabilizer and substituting the brittle min-price ratio with a volume-weighted price deviation from the VWAP, I improve signal quality while maintaining the core objective of liquidity-based mean reversion.

## Insights used
- The current factor (TS_MIN/close) has high turnover (149.4) and negative residual book performance (b2_net_pnl -0.37).
- Expand to price-volume interplay by using volume-weighted price deviations (e.g., VWAP-close spread/volume) to confirm if extreme lows are supported by liquidity.
- Autocorrelation (0.69) is too low for a robust signal, driving excessive turnover (turnover_reg 0.374).

## Concrete changes from the parent
1. **Transitioned from raw channel-based reversal to a liquidity-weighted price-deviation signal; specifically computed the difference between closing price and VWAP, normalized by daily turnover volume.** — Simple price ratios like min-low/close are prone to high turnover and noise. By weighting price deviations with volume, we ensure that the signal prioritizes price movements that are confirmed by liquidity, which typically filters out low-conviction noise.
2. **Applied an EMA-based persistence filter to the raw signal construct; specifically used an EMA(..., span=10) to smooth the signal flow.** — The low autocorrelation (0.69) of the parent model drives excessive gross turnover (149.4). Smoothing the raw signal with an EMA reduces high-frequency noise and churn, improving the turnover regularizer.

