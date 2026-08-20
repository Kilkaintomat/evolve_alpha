# Factor `95de52fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f8f6e491`; explore=`bad3242a`; inspirations=`595e7fa7`, `88f744ca`

## Why this mutation
This mutation preserves the successful liquidity-friction mechanism while integrating a new overnight-intraday gap component and refining the volatility-based regime scaling. By replacing the overly static FX-based scaling with a stock-specific Parkinson range volatility gate and shortening the momentum window, the factor becomes more responsive to idiosyncratic risk and recent trends.

## Insights used
- High factor_autocorr_raw (0.983) suggests the signal is too slow, leading to high signal_turnover_ann (28.2). Reduce EMA(10) smoothness to allow faster response to market microstructure changes.
- Introduce a new mechanism using the gap between open and previous close (overnight vs intraday) to capture microstructure inefficiencies, as the current signal relies solely on residual momentum.
- The momentum window DECAYLINEAR(90) is too long for the current fast-moving market. Shorten this to 40-60 bars to match the observed ic_decay_horizon_raw of 40.

## Concrete changes from the parent
1. **Integrated an overnight-intraday gap component using the log ratio of open-to-previous-close to capture microstructure inefficiencies.** — Adding an uncorrelated source of alpha (overnight effects) diversifies the signal beyond pure momentum, directly addressing the need for non-momentum components.
2. **Replaced FX-based volatility scaling with an adaptive, stock-specific Parkinson range volatility gate.** — Stock-specific volatility is a better proxy for idiosyncratic risk than a system-wide FX series, improving the factor's alignment with micro-regime shifts.
3. **Shortened the decay window for momentum from 90 to 50 bars and reduced EMA smoothing from 10 to 5.** — These changes increase signal responsiveness to recent idiosyncratic return trends, matching the observed information decay horizon and improving recency-weighted RankICIR.

