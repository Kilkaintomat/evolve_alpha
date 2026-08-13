# Factor `e9adc88b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82c0bb36`; explore=`5da4b2fc`; inspirations=`b5e442a2`, `9ece466a`

## Why this mutation
This mutation preserves the robust relative volume and VWAP-pressure mechanism while introducing a critical overnight-gap signal and shortening temporal smoothing to address the signal-turnover and latency issues identified in the lineage. By replacing the 60-bar EMA with a 15-bar decay and incorporating daily gap information, we expect to improve signal responsiveness and RankIC without sacrificing the diversification benefits of the current style-neutral architecture.

## Insights used
- turnover_reduction
- signal_refinement
- new_mechanism

## Concrete changes from the parent
1. **Replaced the sluggish 60-bar EMA temporal smoothing with a 15-bar DECAYLINEAR filter.** — Long EMA windows (60 bars) significantly lag in volatile regimes, which directly increases signal turnover and reduces effective IC; a tighter 15-bar decay enhances responsiveness to short-term alpha signals.
2. **Integrated an overnight-gap component (open/close.shift(1)-1) into the composite signal.** — Overnight gaps capture information from non-trading hours, providing a complementary dimension to intraday volume/price flow; this differentiation helps reduce the style correlation with traditional momentum/reversal factors.
3. **Reduced the CORR window for volume-price flow from 60 to 20 bars.** — Standard 60-bar windows are too static to catch transient liquidity-providing opportunities; 20-bar windows align better with the fast-evolving microstructure signals that drive beta-neutral PnL.

