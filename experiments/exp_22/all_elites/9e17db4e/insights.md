# Factor `9e17db4e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a01281c7`; explore=`31db0be0`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
This model integrates high-signal price-volume interplay with beta-neutralization to improve core skill (RankIC) while reducing the excessive turnover found in Parent 2. By combining a range-based liquidity anomaly with a volatility-weighted residual momentum signal, we aim to deliver a more robust alpha that maintains high coverage and lower transaction-cost decay.

## Insights used
- signal_neutralization
- liquidity_penalty
- strategy_mutation

## Concrete changes from the parent
1. **Implemented explicit beta-neutralization using OLS residuals via REGBETA and MKT_RET.** — This ensures the alpha captures stock-specific performance rather than market drift, which is critical for the long-only book to survive market-wide regimes.
2. **Replaced simple volume-correlation with a liquidity-weighted VWAP pressure signal.** — Using VWAP pressure captures microstructure-driven reversal more effectively than high/volume correlation, which Parent 2 found prone to noise.
3. **Shortened the signal decay window and applied a liquidity-based exponential decay.** — This balances the need for responsiveness with the turnover regularizer penalty, specifically addressing the high churn noted in Parent 2.

