# Factor `e44ff79b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`13fd886f`; explore=`1c9447fc`; inspirations=`b0bd85d0`, `feec0956`

## Why this mutation
I am combining the microstructure price-to-VWAP pressure mechanism (which showed promise in style-neutrality) with a beta-neutralization step and a longer-memory decay function. This balances the need for microstructure alpha with the requirement to suppress high signal turnover, effectively addressing the harmful turnover penalty seen in previous iterations.

## Insights used
- Current mechanism is a style clone (style_max_corr 0.979). The RSI-based momentum is saturated; agent must pivot to non-momentum mechanisms like liquidity, volume-price interaction, or macro-regime conditioning to improve library diversity.
- The signal lacks beta-neutrality. Use REGBETA(ret, mkt_ret, 250) to residualize the factor. This will align the ranking with the beta-neutral book (b2_net_pnl 0.8281) and stabilize performance across regimes.
- Signal turnover is 277.2, causing a heavy fitness penalty. Current factor is too sensitive to daily price-volume noise. Introduce a longer decay (EMA or DECAYLINEAR) on the final ranking to stabilize churn.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the product of trailing 250-bar beta and market returns from the asset returns.** — Beta-neutralization forces the alpha factor to focus on idiosyncratic stock performance rather than market Beta, which is critical for achieving consistent residual returns as demonstrated by the b2_net_pnl metric.
2. **Replaced high-churn rank signals with a 20-bar decay-weighted price-pressure composite.** — Applying a decay-weighted moving average to the price-to-VWAP signal reduces high-frequency noise and stabilizes rank turnover, which directly mitigates the turnover regularizer penalty that plagued previous iterations.

