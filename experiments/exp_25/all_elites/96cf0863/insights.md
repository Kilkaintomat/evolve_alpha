# Factor `96cf0863` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ca5cc2c`; explore=`5df1ebb6`; inspirations=`1103373a`, `55a45986`

## Why this mutation
The mutation replaces the noisy macro-correlation with a volume-weighted liquidity reversal mechanism and corrects the over-smoothing issue by shortening the decay window. This structural shift moves away from failing macro-conditioning back to a stable microstructure-driven reversal signal, effectively balancing responsiveness and turnover.

## Insights used
- over_smoothing
- feature_engineering
- strategy_mutation

## Concrete changes from the parent
1. **Replaced macro-regime coupling with a VWAP-based reversal mechanism.** — The previous macro-correlation was noisy and poorly correlated to returns; replacing it with vwap-adj_close residual captures liquidity-driven mean reversion which is a more structural and persistent anomaly.
2. **Reduced DECAYLINEAR smoothing window from 90 to 30.** — An overly long window (90+) caused high autocorrelation and lagged response; 30 bars provides enough smoothing to lower turnover while keeping the signal responsive to regime shifts.
3. **Implemented SIGNEDPOWER(x, 0.5) for signal dampening.** — Replacing LOG(1+x) with a power transform preserves cross-sectional variance better in the tails while still dampening the impact of extreme outliers, leading to more robust factor exposures.

