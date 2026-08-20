# Factor `1d402261` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`45e6fcff`; explore=`dab5889d`; inspirations=`2b694a72`, `eea0f745`

## Why this mutation
I am addressing the high turnover and staleness issues by reducing the signal smoothing window and incorporating a more reactive microstructure measure. By introducing overnight gap returns and normalizing liquidity pressure, I am creating a more robust, non-linear alpha signal that targets microstructure inefficiencies.

## Insights used
- Signal turnover (33.6) is too high relative to autocorr(0.98), incurring a 0.084 penalty. Reduce smoothing EMA window (60) or strengthen the signal's decay component to improve fitness via lower trade costs.
- The abnormal volume subtraction (vwap_dev - abnormal_vol) lacks scale alignment. Normalize abnormal_vol using ZSCORE before subtracting to prevent volume spikes from washing out price-vwap microstructure information.
- Incorporate overnight gap returns (close(t-1) vs open(t)) as a separate term. Institutional microstructure often manifests in open-gap behavior, providing a unique signal component distinct from standard intraday price-range dynamics.

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 20 and normalized liquidity components.** — Reducing the EMA window increases sensitivity to recent microstructure shifts, helping to combat the staleness observed in the signals. Normalizing abnormal volume using Zscore ensures that extreme liquidity spikes do not overwhelm the core price-VWAP signal.
2. **Added an overnight gap return component to the signal.** — Overnight price gaps often contain information about institutional liquidity demand that is not captured by intraday VWAP divergence. Adding this component increases signal diversity and potential for alpha.

